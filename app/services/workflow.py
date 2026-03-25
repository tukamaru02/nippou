import json
import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import httpx

from app.config import get_settings
from app.prompts import EXTRACTION_SYSTEM_PROMPT, TRANSCRIPTION_PROMPT
from app.schemas import ReportFields, ReportRecord, WorkflowDebug
from app.services.storage import save_report


class WorkflowError(RuntimeError):
    pass


JST = timezone(timedelta(hours=9))


def build_formatted_report(fields: ReportFields, created_at: datetime) -> str:
    lines: list[str] = [
        "【現場日報】",
        f"作成日時: {created_at.astimezone(JST).strftime('%Y-%m-%d %H:%M:%S JST')}",
        f"現場名: {fields.site_name or '-'}",
        f"作業日: {fields.work_date or '-'}",
        f"天気: {fields.weather or '-'}",
        f"人数: {fields.members_count if fields.members_count is not None else '-'}",
        f"作業時間: {(fields.start_time or '-') + ' - ' + (fields.end_time or '-')}",
        "",
        "■ 本日の作業概要",
        fields.work_summary or "-",
        "",
        "■ 作業詳細",
    ]

    lines.extend([f"・{item}" for item in fields.work_details] or ["・記載なし"])
    lines.append("")
    lines.append("■ 問題点")
    lines.extend([f"・{item}" for item in fields.issues] or ["・特記事項なし"])
    lines.append("")
    lines.append("■ 安全上の注意")
    lines.extend([f"・{item}" for item in fields.safety_notes] or ["・特記事項なし"])
    lines.append("")
    lines.append("■ 次回対応")
    lines.extend([f"・{item}" for item in fields.next_actions] or ["・記載なし"])

    if fields.remarks:
        lines.append("")
        lines.append("■ 備考")
        lines.extend([f"・{item}" for item in fields.remarks])

    return "\n".join(lines)


def extract_json_object(raw_text: str) -> dict:
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw_text, re.DOTALL)
        if not match:
            raise WorkflowError("AI の抽出結果を JSON として解釈できませんでした。") from None
        return json.loads(match.group(0))


async def transcribe_audio(filename: str, content_type: str | None, audio_bytes: bytes) -> str:
    settings = get_settings()

    if settings.enable_mock_ai:
        return (
            "今日はA工区で側溝の据付を実施しました。"
            "作業員は4名で、朝8時から17時まで作業しています。"
            "午後に砕石が少し足りなくなったので追加手配しました。"
            "重機まわりの声かけを徹底しています。"
            "明日は埋戻し作業を進める予定です。"
        )

    if not settings.openai_api_key:
        raise WorkflowError("OPENAI_API_KEY が未設定です。.env に設定してください。")

    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    data = {
        "model": settings.transcription_model,
        "language": "ja",
        "response_format": "json",
        "prompt": TRANSCRIPTION_PROMPT,
    }
    files = {
        "file": (
            filename,
            audio_bytes,
            content_type or "application/octet-stream",
        )
    }

    async with httpx.AsyncClient(base_url=settings.openai_base_url, timeout=90.0) as client:
        response = await client.post("/audio/transcriptions", headers=headers, data=data, files=files)
        response.raise_for_status()
        payload = response.json()

    transcript = payload.get("text") or payload.get("transcript")
    if not transcript:
        raise WorkflowError("文字起こし結果が空でした。")

    return transcript.strip()


async def extract_report_fields(transcript: str) -> ReportFields:
    settings = get_settings()

    if settings.enable_mock_ai:
        return ReportFields(
            site_name="A工区",
            work_date=None,
            weather=None,
            members_count=4,
            start_time="08:00",
            end_time="17:00",
            work_summary="A工区で側溝据付を実施し、午後は資材不足に対応しながら作業を進めた。",
            work_details=["側溝据付", "砕石の追加手配"],
            issues=["午後に砕石が不足した"],
            safety_notes=["重機まわりの声かけを徹底した"],
            next_actions=["埋戻し作業を進める"],
            remarks=[],
        )

    if not settings.openai_api_key:
        raise WorkflowError("OPENAI_API_KEY が未設定です。.env に設定してください。")

    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": settings.report_model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {"role": "user", "content": transcript},
        ],
        "temperature": 0.2,
    }

    async with httpx.AsyncClient(base_url=settings.openai_base_url, timeout=90.0) as client:
        response = await client.post("/chat/completions", headers=headers, json=body)
        response.raise_for_status()
        payload = response.json()

    raw_content = payload["choices"][0]["message"]["content"]
    structured = extract_json_object(raw_content)
    return ReportFields.model_validate(structured)


async def create_report_from_audio(
    original_filename: str,
    content_type: str | None,
    audio_bytes: bytes,
) -> ReportRecord:
    settings = get_settings()
    max_size_bytes = settings.max_upload_mb * 1024 * 1024
    if len(audio_bytes) > max_size_bytes:
        raise WorkflowError(f"音声ファイルは {settings.max_upload_mb}MB 以下にしてください。")

    report_id = uuid4().hex
    suffix = Path(original_filename).suffix or ".webm"
    audio_filename = f"{report_id}{suffix}"
    audio_path = settings.upload_dir / audio_filename
    audio_path.write_bytes(audio_bytes)

    transcript = await transcribe_audio(audio_filename, content_type, audio_bytes)
    return await create_report_from_transcript(
        transcript=transcript,
        audio_filename=audio_filename,
        report_id=report_id,
    )


async def create_report_from_transcript(
    transcript: str,
    audio_filename: str = "transcript.txt",
    report_id: str | None = None,
) -> ReportRecord:
    transcript = transcript.strip()
    if not transcript:
        raise WorkflowError("文字起こしテキストが空です。")

    report_id = report_id or uuid4().hex
    fields = await extract_report_fields(transcript)
    created_at = datetime.now(tz=UTC)
    formatted_report = build_formatted_report(fields, created_at)

    report = ReportRecord(
        id=report_id,
        created_at=created_at,
        audio_filename=audio_filename,
        transcript=transcript,
        structured=fields,
        formatted_report=formatted_report,
        workflow=WorkflowDebug(
            transcript=transcript,
            extracted_fields=fields,
        ),
    )
    save_report(report)
    return report

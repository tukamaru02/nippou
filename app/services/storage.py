import json
from pathlib import Path

from app.config import get_settings
from app.schemas import ReportRecord


def ensure_data_dirs() -> None:
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.report_dir.mkdir(parents=True, exist_ok=True)


def save_report(report: ReportRecord) -> Path:
    settings = get_settings()
    ensure_data_dirs()
    output_path = settings.report_dir / f"{report.id}.json"
    output_path.write_text(
        json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


def load_report(report_id: str) -> ReportRecord:
    settings = get_settings()
    report_path = settings.report_dir / f"{report_id}.json"
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    return ReportRecord.model_validate(payload)

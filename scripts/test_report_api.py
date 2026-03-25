from __future__ import annotations

import argparse
import json
import mimetypes
from datetime import datetime
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--audio-path", default="fixtures/audio/sample_normal.wav")
    parser.add_argument("--out-dir", default="fixtures/results")
    args = parser.parse_args()

    audio_path = Path(args.audio_path)
    if not audio_path.exists():
        raise SystemExit(f"audio file was not found: {audio_path}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    content_type = mimetypes.guess_type(audio_path.name)[0] or "application/octet-stream"
    with audio_path.open("rb") as audio_file:
        response = httpx.post(
            f"{args.api_base}/api/reports",
            files={"audio": (audio_path.name, audio_file, content_type)},
            timeout=120.0,
        )

    response.raise_for_status()
    payload = response.json()

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = out_dir / f"report-{timestamp}.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"saved: {out_path}")
    print()
    print(payload["formatted_report"])


if __name__ == "__main__":
    main()

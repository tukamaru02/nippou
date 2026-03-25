from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--text-path", default="fixtures/texts/sample_normal.txt")
    parser.add_argument("--out-dir", default="fixtures/results")
    args = parser.parse_args()

    text_path = Path(args.text_path)
    if not text_path.exists():
        raise SystemExit(f"text file was not found: {text_path}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    transcript = text_path.read_text(encoding="utf-8").strip()
    response = httpx.post(
        f"{args.api_base}/api/reports/from-text",
        json={"transcript": transcript},
        timeout=120.0,
    )
    response.raise_for_status()
    payload = response.json()

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = out_dir / f"report-text-{timestamp}.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"saved: {out_path}")
    print()
    print(payload["formatted_report"])


if __name__ == "__main__":
    main()

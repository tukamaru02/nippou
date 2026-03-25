from __future__ import annotations

import argparse
import json
import mimetypes
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CATALOG_PATH = ROOT_DIR / "fixtures" / "catalog.json"
DEFAULT_RESULTS_DIR = ROOT_DIR / "fixtures" / "results"


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--mode",
        choices=["text", "audio", "all"],
        default="text",
        help="default は text。audio は TTS fixture だと揺れやすい",
    )
    parser.add_argument("--fixture-id", help="特定 fixture だけ評価する")
    parser.add_argument("--catalog-path", default=str(DEFAULT_CATALOG_PATH))
    parser.add_argument("--out-dir", default=str(DEFAULT_RESULTS_DIR))
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="最初の失敗で終了する",
    )
    return parser.parse_args()


def load_catalog(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload["fixtures"]


def resolve_modes(mode: str) -> list[str]:
    if mode == "all":
        return ["text", "audio"]
    return [mode]


def read_fixture_text(path_str: str) -> str:
    return (ROOT_DIR / path_str).read_text(encoding="utf-8").strip()


def call_text_endpoint(client: httpx.Client, api_base: str, transcript: str) -> dict[str, Any]:
    response = client.post(
        f"{api_base}/api/reports/from-text",
        json={"transcript": transcript},
        timeout=120.0,
    )
    response.raise_for_status()
    return response.json()


def call_audio_endpoint(client: httpx.Client, api_base: str, audio_path: Path) -> dict[str, Any]:
    content_type = mimetypes.guess_type(audio_path.name)[0] or "application/octet-stream"
    with audio_path.open("rb") as audio_file:
        response = client.post(
            f"{api_base}/api/reports",
            files={"audio": (audio_path.name, audio_file, content_type)},
            timeout=120.0,
        )
    response.raise_for_status()
    return response.json()


def build_search_text(report: dict[str, Any]) -> str:
    parts = [
        report.get("transcript", ""),
        report.get("formatted_report", ""),
        json.dumps(report.get("structured", {}), ensure_ascii=False),
    ]
    return "\n".join(parts)


def normalize_match_text(text: str) -> str:
    return re.sub(r"[\s\u3000、。・,.\-:：;；/()\[\]{}]+", "", text)


def is_ordered_subsequence(needle: str, haystack: str) -> bool:
    cursor = 0
    for char in needle:
        cursor = haystack.find(char, cursor)
        if cursor == -1:
            return False
        cursor += 1
    return True


def keyword_matches(keyword: str, search_text: str) -> tuple[bool, str]:
    if keyword in search_text:
        return True, "exact"

    normalized_keyword = normalize_match_text(keyword)
    normalized_search = normalize_match_text(search_text)

    if normalized_keyword and normalized_keyword in normalized_search:
        return True, "normalized"

    if normalized_keyword and is_ordered_subsequence(normalized_keyword, normalized_search):
        return True, "ordered-subsequence"

    return False, "missing"


def evaluate_report(fixture: dict[str, Any], report: dict[str, Any]) -> list[CheckResult]:
    checks: list[CheckResult] = []
    structured = report.get("structured", {})
    search_text = build_search_text(report)

    for keyword in fixture.get("expected_keywords", []):
        matched, matched_by = keyword_matches(keyword, search_text)
        checks.append(
            CheckResult(
                name=f"keyword:{keyword}",
                passed=matched,
                details=f"expected keyword '{keyword}', matched_by={matched_by}",
            )
        )

    for field_name, expected_value in fixture.get("expected_numbers", {}).items():
        actual_value = structured.get(field_name)
        checks.append(
            CheckResult(
                name=f"field:{field_name}",
                passed=actual_value == expected_value,
                details=f"expected {field_name}={expected_value!r}, actual={actual_value!r}",
            )
        )

    for field_name in fixture.get("expected_categories", []):
        value = structured.get(field_name)
        passed = bool(value)
        checks.append(
            CheckResult(
                name=f"category:{field_name}",
                passed=passed,
                details=f"expected non-empty category '{field_name}'",
            )
        )

    for pattern in fixture.get("forbidden_patterns", []):
        checks.append(
            CheckResult(
                name=f"forbidden:{pattern}",
                passed=pattern not in search_text,
                details=f"forbidden pattern '{pattern}' must not appear",
            )
        )

    return checks


def save_summary(out_dir: Path, summary: dict[str, Any]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = out_dir / f"evaluation-{timestamp}.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def print_case_result(case: dict[str, Any]) -> None:
    badge = "PASS" if case["passed"] else "FAIL"
    print(f"[{badge}] {case['fixture_id']} ({case['mode']})")
    if case["error"]:
        print(f"  error: {case['error']}")
        return

    for check in case["checks"]:
        marker = "ok" if check["passed"] else "ng"
        print(f"  - {marker}: {check['name']} :: {check['details']}")


def main() -> int:
    args = parse_args()
    catalog_path = Path(args.catalog_path)
    fixtures = load_catalog(catalog_path)
    if args.fixture_id:
        fixtures = [fixture for fixture in fixtures if fixture["id"] == args.fixture_id]

    if not fixtures:
        print("fixture was not found")
        return 2

    summary_cases: list[dict[str, Any]] = []
    overall_passed = True

    with httpx.Client() as client:
        health = client.get(f"{args.api_base}/api/health", timeout=30.0)
        health.raise_for_status()

        for fixture in fixtures:
            for mode in resolve_modes(args.mode):
                case: dict[str, Any] = {
                    "fixture_id": fixture["id"],
                    "mode": mode,
                    "purpose": fixture.get("purpose"),
                    "passed": False,
                    "error": None,
                    "checks": [],
                }

                try:
                    if mode == "text":
                        report = call_text_endpoint(
                            client,
                            args.api_base,
                            read_fixture_text(fixture["text_path"]),
                        )
                    else:
                        report = call_audio_endpoint(
                            client,
                            args.api_base,
                            ROOT_DIR / fixture["audio_path"],
                        )

                    checks = evaluate_report(fixture, report)
                    case["checks"] = [
                        {"name": item.name, "passed": item.passed, "details": item.details}
                        for item in checks
                    ]
                    case["passed"] = all(item.passed for item in checks)
                    case["report_id"] = report.get("id")
                except Exception as exc:
                    case["error"] = str(exc)

                summary_cases.append(case)
                overall_passed = overall_passed and case["passed"]
                print_case_result(case)

                if args.fail_fast and not case["passed"]:
                    summary = {
                        "api_base": args.api_base,
                        "mode": args.mode,
                        "passed": False,
                        "cases": summary_cases,
                    }
                    out_path = save_summary(Path(args.out_dir), summary)
                    print()
                    print(f"saved: {out_path}")
                    return 1

    summary = {
        "api_base": args.api_base,
        "mode": args.mode,
        "passed": overall_passed,
        "cases": summary_cases,
    }
    out_path = save_summary(Path(args.out_dir), summary)

    print()
    print(f"saved: {out_path}")
    print(f"overall: {'PASS' if overall_passed else 'FAIL'}")
    return 0 if overall_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

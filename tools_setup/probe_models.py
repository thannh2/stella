"""Small sequential model probe. No retries, tools, or Windows side effects."""
import argparse
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import re
import sys
import time
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import ROOT, load_settings
from tools_setup.check_gemini import safe_error_detail

MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]
CASES = [
    ("arithmetic", "Chỉ trả lời một số: 2 + 2 bằng bao nhiêu?"),
    ("science", "Giải thích sự khác nhau giữa khối lượng và trọng lượng bằng tiếng Việt, tối đa hai câu. Nêu đơn vị của mỗi đại lượng."),
    ("command_json", 'Chuyển yêu cầu "Chỉnh âm lượng Windows xuống 50%" thành đúng một JSON object có dạng {"action":"set_system_volume","arguments":{"level":50}}. Không thêm lời giải thích, không thực thi thao tác.'),
]


def grade(case, text):
    if case == "arithmetic":
        return "pass" if text.strip().strip(" .") == "4" else "fail"
    if case == "command_json":
        cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip())
        try:
            value = json.loads(cleaned)
        except (ValueError, TypeError):
            return "fail"
        return "pass" if value == {"action": "set_system_volume", "arguments": {"level": 50}} else "fail"
    return "manual_review"


def write_report(report, json_path, markdown_path):
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Model probe — Stella", "", "Started (UTC): " + report["started_utc"], "",
             "One request per case/model; 20-second HTTP timeout, no automatic retry. Requests are interleaved by case, 2 seconds apart.",
             "A successful request means non-empty text, not guaranteed answer quality. Science answers require manual review.",
             "This small sample cannot establish long-term reliability. No OS actions were executed.", "",
             "| Model | Text replies | Errors | Arithmetic | Command JSON | Mean reply latency |",
             "|---|---:|---:|---|---|---:|"]
    for model in MODELS:
        rows = [r for r in report["results"] if r["model"] == model]
        good = [r for r in rows if r["status"] == "ok"]
        checks = {r["case"]: r.get("grade", "error") for r in rows}
        mean = f"{sum(r['seconds'] for r in good) / len(good):.2f}s" if good else "—"
        lines.append(f"| {model} | {len(good)}/{len(rows)} | {len(rows)-len(good)} | {checks.get('arithmetic', 'pending')} | {checks.get('command_json', 'pending')} | {mean} |")
    lines += ["", "## Individual results", ""]
    for row in report["results"]:
        lines += [f"### {row['model']} / {row['case']}",
                  f"Status: {row['status']}; duration: {row['seconds']:.2f}s; HTTP: {row.get('http_code', 'n/a')}",
                  "", row.get("text", row.get("error", "")), ""]
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text("\n".join(lines), encoding="utf-8")


def output_paths(report_path=None, json_path=None):
    """Create distinct per-run paths; refuse pre-existing output before API work."""
    stamp = datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d_%H%M%S_%f%z")
    run_id = stamp + "-" + uuid4().hex[:8]
    report_path = report_path or ROOT / "docs" / "reports" / "models" / (run_id + "-model-probe.md")
    json_path = json_path or ROOT / "data" / "runtime" / "model_probes" / (run_id + ".json")
    if report_path.resolve() == json_path.resolve():
        raise ValueError("--report and --json must use different paths")
    for path in (report_path, json_path):
        if path.exists():
            raise FileExistsError("Output already exists; choose a new path: " + str(path))
    return report_path, json_path


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="New Markdown path; default: timestamped file in docs/reports/models/")
    parser.add_argument("--json", type=Path, help="New JSON path; default: timestamped file in data/runtime/model_probes/")
    args = parser.parse_args()
    try:
        args.report, args.json = output_paths(args.report, args.json)
    except (ValueError, FileExistsError) as exc:
        parser.error(str(exc))
    from google import genai
    from google.genai import types
    from google.genai.errors import APIError
    import httpx
    settings = load_settings()
    if not settings.api_key.strip():
        print("GEMINI_API_KEY is missing.")
        return 1
    report = {"started_utc": datetime.now(timezone.utc).isoformat(),
              "timeout_ms": 20000, "attempts_per_request": 1, "results": []}
    with genai.Client(api_key=settings.api_key.strip(), http_options=types.HttpOptions(
            timeout=20000, retry_options=types.HttpRetryOptions(attempts=1))) as client:
        for case, prompt in CASES:
            for model in MODELS:
                started = time.perf_counter()
                row = {"model": model, "case": case}
                try:
                    response = client.models.generate_content(model=model, contents=prompt)
                    text = (response.text or "").strip()
                    row.update(status="ok" if text else "empty", text=text,
                               grade=grade(case, text) if text else "fail")
                except APIError as exc:
                    row.update(status="api_error", http_code=exc.code,
                               error=safe_error_detail(exc, settings.api_key))
                except httpx.TransportError:
                    row.update(status="network_error", error="Connection failed or timed out")
                except Exception as exc:
                    row.update(status="client_error", error=type(exc).__name__)
                row["seconds"] = round(time.perf_counter() - started, 3)
                report["results"].append(row)
                write_report(report, args.json, args.report)
                print(json.dumps(row, ensure_ascii=False), flush=True)
                time.sleep(2)
    print("Report:", args.report, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

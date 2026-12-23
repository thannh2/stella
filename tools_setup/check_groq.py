"""Independent Groq probe. Default: one request. --suite: up to four requests."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools_setup.check_gemini import safe_error_detail

SYSTEM = {"role": "system", "content": "Trả lời bằng tiếng Việt, ngắn gọn. Chỉ xuất JSON khi được yêu cầu."}


from core_brain.groq_text_chat import DEFAULT_MODEL, request_reply


def command_is_valid(text):
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return False
    return data == {"action": "set_system_volume", "arguments": {"level": 50}}


def run_checks(client, model, suite=False, output=print):
    def ask(label, messages, json_mode=False):
        started = time.perf_counter()
        answer = request_reply(client, model, messages, json_mode)
        output(f"{label} ({time.perf_counter() - started:.2f}s): {answer}")
        return answer

    answer = ask("Phép tính", [SYSTEM, {"role": "user", "content": "Chỉ trả lời một số: 2 + 2 bằng bao nhiêu?"}])
    if answer.strip(" .") != "4":
        output("Chưa đạt: phép tính không trả đúng một số 4.")
        return 2
    if not suite:
        output("Đạt bước kết nối Groq.")
        return 0

    history = [SYSTEM, {"role": "user", "content": "Tên dự án của tôi là Stella. Mục tiêu là học vật lý 15 phút mỗi ngày. Chỉ xác nhận ngắn gọn."}]
    first = ask("Hội thoại lượt 1", history)
    history = history + [{"role": "assistant", "content": first},
                         {"role": "user", "content": "Tên dự án và số phút học mỗi ngày tôi vừa nói là gì?"}]
    followup = ask("Hội thoại lượt 2", history)
    memory_pass = "stella" in followup.casefold() and bool(re.search(r"\b15\b", followup))
    command = ask("Lệnh JSON", [SYSTEM, {"role": "user", "content":
        'Chuyển yêu cầu chỉnh âm lượng Windows xuống 50% thành JSON: {"action":"set_system_volume","arguments":{"level":50}}. Không thực thi thao tác.'}], True)
    json_pass = command_is_valid(command)
    output("Giữ ngữ cảnh: " + ("ĐẠT" if memory_pass else "CẦN KIỂM TRA"))
    output("Lệnh JSON: " + ("ĐẠT" if json_pass else "CHƯA ĐẠT"))
    output("Lệnh chỉ được kiểm tra cấu trúc, không thực thi trên Windows.")
    return 0 if memory_pass and json_pass else 2


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", action="store_true", help="Test arithmetic, two-turn context and JSON; up to four requests.")
    args = parser.parse_args()
    try:
        from dotenv import load_dotenv
        import httpx
    except ImportError:
        print("Hãy dùng Python trong .venv đã cài python-dotenv và httpx.")
        return 1
    load_dotenv(ROOT / ".env")
    key = os.getenv("GROQ_API_KEY", "").strip()
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    if not key or key in {"gsk", "gsk_"}:
        print("GROQ_API_KEY chưa đầy đủ. Điền toàn bộ key trong .env, không chỉ tiền tố gsk.")
        return 1
    print("Groq · Model:", model, flush=True)
    print("Không tự thử lại; tối đa " + ("4" if args.suite else "1") + " yêu cầu.", flush=True)
    try:
        with httpx.Client(headers={"Authorization": "Bearer " + key},
                          timeout=30, follow_redirects=False) as client:
            return run_checks(client, model, args.suite,
                              output=lambda text: print(text, flush=True))
    except httpx.HTTPStatusError as exc:
        print("Lỗi Groq HTTP:", exc.response.status_code)
        try:
            message = exc.response.json().get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            message = "API không trả lỗi JSON đọc được."
        print("Chi tiết:", safe_error_detail(SimpleNamespace(message=message), key))
        if exc.response.status_code == 429:
            print("Đã chạm hạn mức; lần thử dừng tại đây.")
        return 1
    except httpx.TransportError:
        print("Lỗi kết nối hoặc hết thời gian chờ. Chưa xác nhận kết nối Groq.")
        return 1
    except Exception as exc:
        print("Không hoàn thành lần thử. Loại lỗi:", type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

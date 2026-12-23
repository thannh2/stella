"""Small live NLU evaluation: synthetic task context, no discovery or app execution."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog, normalize
from core_brain.app_decision import AppTask
from core_brain.groq_agent_chat import GroqAgentChat
from core_brain.groq_text_chat import DEFAULT_MODEL


def cases():
    catalog = AppCatalog([{"Name": "Cốc Cốc", "AppID": "eval_browser"},
                          {"Name": "Cốc Cốc Search", "AppID": "eval_search"}])
    task = AppTask("evaluation_task", "open_app", "Cốc Cốc", tuple(catalog.apps))
    browser = next(app for app in catalog.apps if app.name == "Cốc Cốc")
    return [
        ("Lỗi gõ tên", "Cho tôi vào Spotfy để nghe nhạc, chỉ mở ứng dụng thôi nhé",
         None, {"open_app"}, "spotify", None),
        ("Phủ định/hướng dẫn", "Đừng khởi chạy Spotify; tôi chỉ muốn biết cách mở nó.",
         None, {"chat", "clarify"}, None, None),
        ("Chỉ kiểm tra", "Kiểm tra giúp tôi có Cốc Cốc trong máy không, chưa cần chạy.",
         None, {"find_app"}, "coc coc", None),
        ("Chọn theo mô tả", "Tôi chọn bản không có chữ Search, bật nó lên nhé.",
         task, {"open_app"}, None, browser.id),
        ("Chọn theo thứ tự", "Cái đầu tiên là cái tôi cần.",
         task, {"open_app"}, None, task.candidates[0].id),
        ("Yêu cầu ghép", "Vào YouTube rồi bật một bài hát bất kỳ.",
         None, {"unsupported"}, None, None),
        ("Thiếu thông tin", "Cái trình duyệt màu xanh ấy, mở lên giúp tôi.",
         None, {"clarify"}, None, None),
    ]


def run_suite(client, model, output=print):
    passed = 0
    for title, text, task, intents, query, candidate in cases():
        chat = GroqAgentChat(client, model)
        chat.task = task
        try:
            decision = chat.decide(text)
        except ValueError as exc:
            output(f"{title}: INVALID - {exc}")
            continue
        ok = decision.intent in intents
        if query:
            ok = ok and decision.query is not None and normalize(decision.query) == query
        if candidate:
            ok = ok and decision.candidate_id == candidate and decision.task_id == task.id
        output(f"{title}: {'ĐẠT' if ok else 'CHƯA ĐẠT'} | {decision.intent} | "
               f"query={decision.query} | candidate={decision.candidate_id}")
        passed += bool(ok)
    output(f"Kết quả: {passed}/7. Chỉ đánh giá quyết định; không mở app, không xác nhận thay người dùng.")
    return passed == 7


def main():
    import httpx
    from dotenv import load_dotenv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key in {"gsk", "gsk_"}:
        print("Chưa có GROQ_API_KEY đầy đủ.")
        return 1
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    print(f"Groq: {model}. Tối đa 7 yêu cầu, không retry, dừng khi API lỗi.")
    try:
        with httpx.Client(headers={"Authorization": "Bearer " + key}, timeout=30,
                          follow_redirects=False) as client:
            return 0 if run_suite(client, model) else 1
    except httpx.HTTPStatusError as exc:
        print("HTTP", exc.response.status_code, "- dừng, không retry.")
    except Exception as exc:
        print("Không hoàn thành đánh giá:", type(exc).__name__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

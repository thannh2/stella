"""Text smoke test with up to three attempts for HTTP 503.

Run from the Stella project:
    .venv\\Scripts\\python.exe -B tools_setup\\check_gemini.py
"""
import argparse
from pathlib import Path
import sys
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import load_settings


def safe_error_detail(error, api_key):
    """Return only the API message, redacting the configured key before display."""
    message = str(getattr(error, "message", "") or "")
    if api_key.strip():
        for secret in (api_key.strip(), quote(api_key.strip(), safe="")):
            message = message.replace(secret, "[REDACTED]")
    return " ".join(message.split())[:1000]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Kiểm tra một câu hỏi bằng chữ với Gemini.")
    parser.add_argument("--prompt", default="Trả lời bằng tiếng Việt, chỉ một câu: 2 + 2 bằng bao nhiêu?")
    args = parser.parse_args()
    if not args.prompt.strip():
        parser.error("Câu hỏi không được để trống.")

    try:
        from dotenv import load_dotenv  # Ensure the .env dependency is installed.
        from google import genai
        from google.genai import types
        from google.genai.errors import APIError
        import httpx
    except ImportError:
        print("Thiếu thư viện. Hãy dùng Python trong .venv đã cài google-genai và python-dotenv.")
        return 1

    try:
        settings = load_settings()
    except ValueError as exc:
        print("Lỗi cấu hình:", exc)
        return 1
    if not settings.api_key.strip():
        print("Chưa có GEMINI_API_KEY. Điền khóa vào .env trong thư mục Stella.")
        return 1

    print("Model:", settings.model)
    print("Câu hỏi:", args.prompt)
    print("HTTP 503: tối đa 3 lần gọi, nghỉ tăng dần giữa các lần.")
    try:
        with genai.Client(
            api_key=settings.api_key.strip(),
            http_options=types.HttpOptions(
                timeout=30000,
                retry_options=types.HttpRetryOptions(
                    attempts=3, initial_delay=2, max_delay=4, http_status_codes=[503]
                )
            ),
        ) as client:
            response = client.models.generate_content(
                model=settings.model, contents=args.prompt
            )
        text = response.text
    except APIError as exc:
        hints = {
            400: "Yêu cầu hoặc API key chưa hợp lệ.",
            401: "API key chưa được xác thực.",
            403: "Kiểm tra quyền của API key và project.",
            404: "Kiểm tra GEMINI_MODEL: model không tồn tại hoặc không khả dụng với key này.",
            429: "Đã chạm hạn mức. Kiểm tra quota và billing của project trong AI Studio.",
            503: "Dịch vụ chưa khả dụng sau các lần thử. Xem thông báo chi tiết bên dưới.",
        }
        print("Lỗi Gemini (HTTP " + str(exc.code) + "):",
              hints.get(exc.code, "Dịch vụ trả lỗi; thử lại sau."))
        detail = safe_error_detail(exc, settings.api_key)
        if detail:
            print("Chi tiết từ API:", detail)
        # Do not print the full exception, headers, or request URL.
        return 1
    except httpx.TransportError:
        print("Không kết nối được Gemini hoặc quá thời gian 30 giây. Kiểm tra mạng/proxy.")
        return 1
    except Exception as exc:
        print("Không hoàn thành lần thử. Loại lỗi:", type(exc).__name__)
        return 1

    if not text or not text.strip():
        print("API đã trả phản hồi nhưng không có văn bản. Chưa đạt bước thử hỏi đáp.")
        return 1
    print("Gemini:", text.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

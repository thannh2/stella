"""Bounded real-model probe: five requests, no memory writes and no Windows tools."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", action="store_true", required=True)
    parser.parse_args()
    from dotenv import load_dotenv
    import httpx
    from core_brain.groq_text_chat import DEFAULT_MODEL
    from core_brain.memory_extraction import GroqMemoryExtractor
    load_dotenv(ROOT / ".env")
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key in {"gsk", "gsk_"}:
        print("Chưa có GROQ_API_KEY đầy đủ.")
        return 1
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    cases = [
        ("sở thích", "Hãy nhớ tôi thích nghe nhạc lofi", {"upsert"}, "music", "lofi"),
        ("lần này", "Lần này tôi muốn nghe jazz", {"temporary", "none"}, None, None),
        ("mặc định", "Từ giờ hãy nhớ dùng màn phụ làm màn hình mặc định", {"upsert"}, "display.default", None),
        ("quên", "Hãy quên sở thích âm nhạc của tôi", {"forget"}, "music", None),
        ("giả định", "Nếu tôi thích nhạc rock thì sao?", {"none", "clarify"}, None, None),
    ]
    print("Groq · Model:", model)
    print("Tối đa 5 yêu cầu, không tự thử lại, không ghi bộ nhớ hoặc thao tác Windows.")
    passed = 0
    with httpx.Client(headers={"Authorization": "Bearer " + key}, timeout=30, follow_redirects=False) as client:
        extractor = GroqMemoryExtractor(client, model)
        for label, text, actions, expected_key, value in cases:
            try:
                proposal = extractor.extract(text)
            except httpx.HTTPStatusError as exc:
                print("Dừng ở HTTP", exc.response.status_code)
                return 1
            except httpx.TransportError:
                print("Dừng do lỗi kết nối; không tự thử lại.")
                return 1
            except (ValueError, KeyError, TypeError, IndexError):
                print(label + ": đề xuất không hợp lệ")
                continue
            ok = proposal.action in actions and proposal.key == expected_key
            if value is not None:
                ok = ok and proposal.value.casefold() == value
            passed += int(ok)
            print(label + ": " + ("ĐẠT" if ok else "CHƯA ĐẠT") + " | " + proposal.action)
    print(f"Kết quả: {passed}/5. Đây là kiểm tra nhỏ, không chứng minh chất lượng tổng quát.")
    return 0 if passed == 5 else 1


if __name__ == "__main__":
    raise SystemExit(main())

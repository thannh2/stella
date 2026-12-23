"""Offline memory console: python -B tools_setup/memory_cli.py"""
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core_brain.memory_store import MemoryStore, handle_memory_command, HELP


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        with MemoryStore(ROOT / "data" / "runtime" / "memory.sqlite3") as store:
            print("Stella · Bộ nhớ cục bộ, không gọi API. /quit để thoát.\n" + HELP)
            while True:
                try:
                    text = input("Bộ nhớ: ").strip()
                except (EOFError, KeyboardInterrupt):
                    return 0
                if text.casefold() == "/quit":
                    return 0
                try:
                    result = handle_memory_command(store, text)
                    print(result[0] if result else "Gõ /memory help để xem lệnh.")
                except (ValueError, sqlite3.Error):
                    print("Không hoàn thành lệnh; kiểm tra cú pháp hoặc tệp bộ nhớ. Chưa xác nhận đã lưu.")
    except (OSError, ValueError, sqlite3.Error):
        print("Không mở được bộ nhớ. Không tạo dữ liệu thay thế.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

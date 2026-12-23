"""Inspect installed Start Menu entries, without opening apps or calling AI."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import AppCatalog, CatalogError


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Tìm ứng dụng trong danh mục Windows; chỉ đọc.")
    parser.add_argument("query", nargs="?", help="Tên hoặc một phần tên ứng dụng")
    parser.add_argument("--list", action="store_true", help="Xem một phần danh mục khi không nhập tên")
    parser.add_argument("--limit", type=int, default=10, help="Số kết quả tối đa, từ 1 đến 20")
    args = parser.parse_args()
    if not 1 <= args.limit <= 20:
        parser.error("--limit phải nằm trong khoảng 1–20.")
    if args.query is not None and not args.query.strip():
        parser.error("Tên ứng dụng cần tìm không được trống.")
    try:
        catalog = AppCatalog.discover()
        print(f"Đã đọc {len(catalog.apps)} ứng dụng từ Start Menu của tài khoản Windows đang chạy.")
        print("Chỉ đọc danh mục; chưa mở ứng dụng và không gọi API.")
        if args.query is not None:
            matches = catalog.find_apps(args.query, args.limit)
            if not matches:
                print("Không tìm thấy tên phù hợp trong danh mục này.")
                print("Ứng dụng portable hoặc không có mục Start Menu có thể chưa xuất hiện.")
                return 0
        elif args.list:
            matches = catalog.apps[:args.limit]
        else:
            print('Thử: python -B tools_setup\\find_apps.py spotify')
            print('Hoặc: python -B tools_setup\\find_apps.py --list')
            return 0
        for app in matches:
            print(f"- {app.name} | ID: {app.id}")
        print("Hiển thị", len(matches), "kết quả; không tự chọn khi có nhiều ứng dụng.")
        return 0
    except (CatalogError, ValueError) as exc:
        print("Lỗi:", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

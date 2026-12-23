"""Open one discovered Windows app by opaque ID. No AI calls."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_brain.app_catalog import CatalogError
from core_brain.app_launcher import LaunchError, open_app, resolve_app


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Mở ứng dụng bằng ID do find_apps trả về.")
    parser.add_argument("app_id", help="ID nội bộ app_...; không phải tên hoặc đường dẫn app")
    parser.add_argument("--check", action="store_true", help="Chỉ tra lại ID và tên, không khởi chạy")
    args = parser.parse_args()
    try:
        if args.check:
            app = resolve_app(args.app_id)
            print(f"ID hợp lệ: {app.id} → {app.name}")
            print("Chỉ kiểm tra; chưa mở ứng dụng.")
            return 0
        result = open_app(args.app_id)
        print(f"Đã gửi yêu cầu mở: {result.name} | ID: {result.id}")
        print("Chưa tự xác minh cửa sổ. Hãy kiểm tra ứng dụng trên màn hình.")
        print("Không gọi API và không thực thi lệnh shell do người dùng cung cấp.")
        return 0
    except (CatalogError, LaunchError) as exc:
        print("Lỗi:", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

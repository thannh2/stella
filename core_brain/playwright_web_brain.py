"""Adapter for a user-authenticated model page. CSS selectors are configurable."""
import time


class WebBrain:
    def __init__(self, settings):
        self.settings = settings

    def answer(self, prompt, context):
        from playwright.sync_api import sync_playwright
        cfg = self.settings
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(cfg.cdp_url, timeout=10000)
            page = next((tab for tab in browser.contexts[0].pages
                         if tab.url.split("?")[0] == cfg.web_url.split("?")[0]), None)
            if page is None:
                page = browser.contexts[0].new_page()
                page.goto(cfg.web_url, timeout=30000)
            answers = page.locator(cfg.web_answer)
            previous_count = answers.count()
            editor = page.locator(cfg.web_input).first
            editor.fill("Trả lời theo persona trong ngữ cảnh, giải thích tối đa ba câu và code riêng. "
                        "Bạn không có công cụ máy tính, không khẳng định đã thao tác hệ thống.\n"
                        "NGỮ CẢNH:\n" + context + "\nYÊU CẦU:\n" + prompt, timeout=15000)
            editor.press("Enter")
            return self.wait_answer(page, previous_count)

    def wait_answer(self, page, previous_count, timeout=120):
        deadline = time.monotonic() + timeout
        last, stable_since = "", None
        while time.monotonic() < deadline:
            page.wait_for_timeout(500)
            answers = page.locator(self.settings.web_answer)
            count = answers.count()
            if count <= previous_count:
                continue
            current = answers.last.inner_text().strip()
            if not current:
                continue
            if current != last:
                last, stable_since = current, time.monotonic()
            stop = page.locator(self.settings.web_stop)
            generating = any(stop.nth(i).is_visible() for i in range(stop.count()))
            if stable_since is not None and time.monotonic() - stable_since >= 1.5 and not generating:
                return current
        raise TimeoutError("Web chưa có câu trả lời mới ổn định; kiểm tra đăng nhập và CSS selectors")

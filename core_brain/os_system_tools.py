"""Validated desktop operations, with no arbitrary shell execution."""
import subprocess
import webbrowser
from urllib.parse import quote, urlparse


class SystemTools:
    def __init__(self, settings, memory):
        self.settings, self.memory = settings, memory
        self.functions = {f.__name__: f for f in (
            self.set_system_volume, self.media_control, self.open_app_or_url,
            self.youtube_play, self.discord_play_music, memory.save_new_memory)}

    def set_system_volume(self, level: int) -> str:
        """Set Windows volume to an integer percentage from 0 to 100."""
        if isinstance(level, bool) or not isinstance(level, int) or not 0 <= level <= 100:
            raise ValueError("Volume must be an integer between 0 and 100")
        import comtypes
        from pycaw.pycaw import AudioUtilities
        comtypes.CoInitialize()
        try:
            AudioUtilities.GetSpeakers().EndpointVolume.SetMasterVolumeLevelScalar(level / 100, None)
        finally:
            comtypes.CoUninitialize()
        return f"Âm lượng: {level}%."

    def media_control(self, action: str) -> str:
        """Send a media key. action must be play_pause, next, or mute."""
        keys = {"play_pause": "play/pause media", "next": "next track", "mute": "volume mute"}
        if action not in keys:
            raise ValueError("Unknown media action")
        import keyboard
        keyboard.send(keys[action])
        return f"Đã gửi phím {action}."

    def open_app_or_url(self, target: str) -> str:
        """Open an HTTP(S) URL or allowlisted app: notepad, calculator, paint."""
        apps = {"notepad": "notepad.exe", "calculator": "calc.exe", "paint": "mspaint.exe"}
        if target in apps:
            subprocess.Popen([apps[target]])
        elif urlparse(target).scheme in {"https", "http"} and urlparse(target).hostname:
            if not webbrowser.open(target):
                raise RuntimeError("Windows could not open the URL")
        else:
            raise ValueError("Use an HTTP(S) URL or an allowlisted app name")
        return "Đã mở: " + target

    def youtube_play(self, query: str) -> str:
        """Search YouTube and open the first matching video in the CDP browser."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(self.settings.cdp_url, timeout=10000)
            page = browser.contexts[0].new_page()
            page.goto("https://www.youtube.com/results?search_query=" + quote(query), timeout=30000)
            page.locator("ytd-video-renderer a#video-title").first.click(timeout=15000)
        return "Đã mở video YouTube đầu tiên; trình duyệt có thể yêu cầu bấm phát."

    def discord_play_music(self, song_name: str, bot_prefix: str = "m!p") -> str:
        """Send a prefix music-bot command to the configured Discord channel. Slash commands unsupported."""
        url = self.settings.discord_channel_url
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "discord.com" or not parsed.path.startswith("/channels/"):
            raise ValueError("Set DISCORD_CHANNEL_URL to a specific https://discord.com/channels/... channel")
        if (not song_name.strip() or any(c in song_name + bot_prefix for c in "\r\n")
                or bot_prefix.startswith("/") or "@" in song_name + bot_prefix):
            raise ValueError("Use a song and prefix command without mentions or newlines")
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(self.settings.cdp_url, timeout=10000)
            context = browser.contexts[0]
            page = next((tab for tab in context.pages if tab.url.rstrip("/") == url.rstrip("/")), None)
            if page is None:
                page = context.new_page()
                page.goto(url, timeout=30000)
            editor = page.locator('[role="textbox"][contenteditable="true"]').last
            editor.fill(f"{bot_prefix} {song_name}", timeout=15000)
            editor.press("Enter")
        return "Đã gửi lệnh bot; cần bot hỗ trợ prefix và đang ở kênh thoại."

    def dispatch(self, name, args):
        if name not in self.functions:
            return {"error": "Unknown tool"}
        try:
            return {"result": self.functions[name](**args)}
        except Exception as exc:
            return {"error": str(exc)}

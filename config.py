"""All paths are relative to Stella, independent of the working directory."""
from dataclasses import dataclass, field
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent


def parse_force_cpu(value):
    """Only an explicit 0 enables automatic CPU/GPU selection."""
    value = value.strip()
    if value not in {"0", "1"}:
        raise ValueError("FORCE_CPU must be 1 (CPU only) or 0 (automatic CPU/GPU)")
    return value == "1"


def parse_cpu_affinity(value):
    """Parse logical processor IDs; topology must be checked on the target PC."""
    if not value.strip():
        return ()
    try:
        cpus = tuple(int(part.strip()) for part in value.split(","))
    except ValueError as exc:
        raise ValueError("CPU_AFFINITY must be empty or comma-separated non-negative integers") from exc
    if any(cpu < 0 for cpu in cpus) or len(set(cpus)) != len(cpus):
        raise ValueError("CPU_AFFINITY IDs must be non-negative and unique")
    return cpus


@dataclass
class Settings:
    data_dir: Path = field(default_factory=lambda: ROOT / "data")
    api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
    force_cpu: bool = field(default_factory=lambda: parse_force_cpu(os.getenv("FORCE_CPU", "1")))
    cpu_threads: int = 8
    cpu_affinity: tuple = field(default_factory=lambda: parse_cpu_affinity(os.getenv("CPU_AFFINITY", "")))
    min_free_vram_mb: int = 2500
    max_used_vram_mb: int = 5500
    max_gpu_util: int = 75
    max_system_cpu: float = 40.0
    max_tree_ram_mb: int = 3000
    tts_timeout: float = 180
    sample_rate: int = 16000
    silence_seconds: float = 0.8
    max_record_seconds: float = 30
    whisper_model: str = "base"
    hotkey: str = "alt+space"
    wake_model: str = field(default_factory=lambda: os.getenv("WAKE_MODEL", ""))
    cdp_url: str = "http://127.0.0.1:9222"
    web_url: str = field(default_factory=lambda: os.getenv("WEB_URL", "https://gemini.google.com/app"))
    web_input: str = field(default_factory=lambda: os.getenv("WEB_INPUT_SELECTOR", 'rich-textarea [contenteditable="true"]'))
    web_answer: str = field(default_factory=lambda: os.getenv("WEB_ANSWER_SELECTOR", "model-response .markdown"))
    web_stop: str = field(default_factory=lambda: os.getenv("WEB_STOP_SELECTOR", 'button[aria-label*="Stop"], button[aria-label*="Dừng"]'))
    discord_channel_url: str = field(default_factory=lambda: os.getenv("DISCORD_CHANNEL_URL", ""))
    terminology: str = "Python, API, Docker, Server, Database, Frontend, Backend, Fix bug, Deploy, VRAM, Render, Discord"


def load_settings():
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    return Settings()

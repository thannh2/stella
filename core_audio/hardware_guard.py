"""Conservative admission and monitoring; thresholds are not kernel hard caps."""
from dataclasses import dataclass
import threading
import time


@dataclass(frozen=True)
class GPUSnapshot:
    free_mb: float
    used_mb: float
    utilization: float


def read_gpu():
    try:
        import pynvml
        pynvml.nvmlInit()
        try:
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            memory = pynvml.nvmlDeviceGetMemoryInfo(handle)
            return GPUSnapshot(memory.free / 1024**2, memory.used / 1024**2,
                               pynvml.nvmlDeviceGetUtilizationRates(handle).gpu)
        finally:
            pynvml.nvmlShutdown()
    except Exception:
        return None


class HardwareGuard:
    def __init__(self, settings, gpu_reader=read_gpu):
        self.settings, self.gpu_reader = settings, gpu_reader
        self.lock = threading.RLock()
        self.cancel = threading.Event()

    def set_force_cpu(self, enabled):
        with self.lock:
            self.settings.force_cpu = bool(enabled)
            if enabled:
                self.cancel.set()

    def get_optimal_device(self):
        with self.lock:
            if self.settings.force_cpu:
                return "cpu"
            gpu = self.gpu_reader()
            cfg = self.settings
            if (gpu is None or gpu.free_mb < cfg.min_free_vram_mb or
                    gpu.used_mb > cfg.max_used_vram_mb or gpu.utilization > cfg.max_gpu_util):
                return "cpu"
            return "cuda"

    def admit_cpu_work(self):
        import psutil
        if psutil.cpu_percent(interval=0.1) > self.settings.max_system_cpu:
            raise RuntimeError("CPU đang bận; tạm hoãn xử lý giọng nói")
        if self.tree_ram_mb() >= self.settings.max_tree_ram_mb:
            raise RuntimeError("Agent đã chạm ngưỡng RAM cấu hình")

    @staticmethod
    def tree_ram_mb():
        import psutil
        parent = psutil.Process()
        total = 0
        for process in [parent] + parent.children(recursive=True):
            try:
                total += process.memory_info().rss
            except psutil.Error:
                pass
        return total / 1024**2

    def configure_process(self):
        import psutil
        process = psutil.Process()
        if self.settings.cpu_affinity:
            process.cpu_affinity(list(self.settings.cpu_affinity))
        if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
            process.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)

    def wait_child(self, child):
        deadline = time.monotonic() + self.settings.tts_timeout
        try:
            while child.poll() is None:
                if time.monotonic() >= deadline:
                    raise TimeoutError("TTS quá thời gian cho phép")
                if self.cancel.is_set():
                    raise RuntimeError("Đã dừng TTS do thay đổi chế độ hoặc thoát ứng dụng")
                if self.tree_ram_mb() >= self.settings.max_tree_ram_mb:
                    raise RuntimeError("Đã dừng TTS do vượt ngưỡng RAM")
                time.sleep(0.1)
            if child.returncode:
                raise RuntimeError(f"Tiến trình TTS lỗi (exit {child.returncode}); xem data/runtime/tts.log")
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except Exception:
                    child.kill()
                    child.wait()

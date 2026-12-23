"""Each clone job has its own process so its CUDA context dies on worker exit."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


class VoiceClone:
    def __init__(self, settings, guard):
        self.settings, self.guard = settings, guard

    def synthesize(self, text):
        ref = self.settings.data_dir / "voice_samples" / "ref_calm.wav"
        if not ref.exists():
            raise FileNotFoundError("Chưa có ref_calm.wav; chạy công cụ chuẩn bị giọng")
        self.guard.admit_cpu_work()
        with self.guard.lock:
            self.guard.cancel.clear()
            device = self.guard.get_optimal_device()
        runtime = self.settings.data_dir / "runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        descriptor, output = tempfile.mkstemp(suffix=".wav", dir=runtime)
        os.close(descriptor)
        output = Path(output)
        job = dict(text=text, ref=str(ref), output=str(output), device=device,
                   threads=self.settings.cpu_threads, affinity=self.settings.cpu_affinity)
        env = os.environ.copy()
        env.update(OMP_NUM_THREADS=str(self.settings.cpu_threads), MKL_NUM_THREADS=str(self.settings.cpu_threads))
        if device == "cpu":
            env["CUDA_VISIBLE_DEVICES"] = "-1"
        try:
            with (runtime / "tts.log").open("w", encoding="utf-8") as log:
                child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--worker"],
                                         stdin=subprocess.PIPE, stdout=log, stderr=log, env=env,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                try:
                    child.stdin.write(json.dumps(job).encode("utf-8"))
                    child.stdin.close()
                    self.guard.wait_child(child)
                finally:
                    if child.poll() is None:
                        child.terminate()
                        child.wait(timeout=5)
            import soundfile as sf
            audio, sample_rate = sf.read(output, dtype="float32")
            if not len(audio):
                raise RuntimeError("TTS tạo file âm thanh rỗng")
            return audio, sample_rate, device
        finally:
            output.unlink(missing_ok=True)


def worker():
    job = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    import psutil
    process = psutil.Process()
    if job["affinity"]:
        process.cpu_affinity(job["affinity"])
    if hasattr(psutil, "BELOW_NORMAL_PRIORITY_CLASS"):
        process.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    from vieneu import Vieneu
    tts = Vieneu(mode="v3turbo", device=job["device"], threads=job["threads"], max_batch_size=1)
    audio = tts.infer(job["text"], ref_audio=job["ref"], denoise=False)
    tts.save(audio, job["output"])


if __name__ == "__main__":
    worker()

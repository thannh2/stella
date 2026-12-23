class CPUWhisper:
    def __init__(self, settings, guard):
        self.settings, self.guard = settings, guard
        self.model = None

    def transcribe(self, audio):
        self.guard.admit_cpu_work()
        if self.model is None:
            from faster_whisper import WhisperModel
            self.model = WhisperModel(self.settings.whisper_model, device="cpu", compute_type="int8",
                                      cpu_threads=self.settings.cpu_threads, num_workers=1)
        segments, _ = self.model.transcribe(audio, language="vi", beam_size=3,
                                            initial_prompt=self.settings.terminology, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments).strip()

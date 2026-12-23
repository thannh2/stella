"""Recognize explicit local commands before any request is sent to an LLM."""
import subprocess
import unicodedata
from .task_manager import TaskManager, TaskDenied


def handle_local_command(text, task_manager=None):
    """Return a result for handled commands, or None for a normal chat message."""
    normalized = " ".join(unicodedata.normalize("NFC", text).casefold().split())
    if normalized not in {"mở notepad", "mo notepad", "open notepad"}:
        return None
    manager = task_manager if task_manager is not None else TaskManager()
    task = manager.begin(text, kind="local_notepad")
    try:
        manager.consume(task.id, "open_notepad", "notepad.exe")
        subprocess.Popen(["notepad.exe"], shell=False)
    except (OSError, TaskDenied) as exc:
        manager.finish(task.id, "failed")
        return "Không mở được Notepad (" + type(exc).__name__ + (": " + str(exc) if isinstance(exc, TaskDenied) else "") + ")."
    except BaseException:
        manager.finish(task.id, "cancelled")
        raise
    manager.finish(task.id)
    return "\u0110\u00e3 g\u1eedi y\u00eau c\u1ea7u m\u1edf Notepad."

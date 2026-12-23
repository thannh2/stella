"""Exercise persistence through separate processes in a temporary DB, without APIs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def worker(path, phase):
    from core_brain.memory_store import MemoryStore
    def require(condition, message):
        if not condition:
            raise RuntimeError(message)
    with MemoryStore(path) as store:
        if phase == "write":
            store.put("preference", "music", "lofi")
        elif phase == "read":
            require(json.loads(store.context("music"))[0]["value"] == "lofi", "Restart recall failed")
        elif phase == "update":
            store.put("preference", "music", "jazz")
        elif phase == "read_updated":
            require(json.loads(store.context("music"))[0]["value"] == "jazz", "Update recall failed")
            require(store.search("lofi") == [], "Superseded fact returned")
        elif phase == "forget":
            store.forget("preference", "music")
        elif phase == "read_forgotten":
            require(store.context("music jazz lofi") == "", "Forgotten fact returned")
        else:
            raise ValueError("Unknown check phase")


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3])
        return 0
    if len(sys.argv) != 1:
        print("Run without arguments for an isolated temporary-memory check.")
        return 2
    with tempfile.TemporaryDirectory(prefix="stella-memory-check-") as folder:
        path = str(Path(folder) / "memory.sqlite3")
        for phase in ("write", "read", "update", "read_updated", "forget", "read_forgotten"):
            result = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--worker", path, phase],
                                    cwd=ROOT, capture_output=True, timeout=20)
            if result.returncode:
                print("FAIL:", phase, "(no API or real memory was used)")
                return 1
            print("PASS:", phase)
    print("6 independent processes passed. Temporary DB removed; no API or real memory used.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

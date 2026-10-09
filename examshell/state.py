import json
import os
import time
from pathlib import Path


def default_state_path():
    home = os.environ.get("EXAMSHELL_HOME")
    base = Path(home) if home else Path.home() / ".examshell"
    return base / "state.json"


def _empty():
    return {"sessions": [], "exercises": {}}


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _empty()
        if (not isinstance(data, dict)
                or not isinstance(data.get("sessions"), list)
                or not isinstance(data.get("exercises"), dict)):
            return _empty()

        def count(v):
            return isinstance(v, int) and not isinstance(v, bool)
        data["exercises"] = {
            k: v for k, v in data["exercises"].items()
            if isinstance(v, dict) and count(v.get("attempts")) and count(v.get("passed"))}
        data["sessions"] = [s for s in data["sessions"] if isinstance(s, dict)]
        return data

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    def record_attempt(self, key, passed):
        ex = self.data["exercises"].setdefault(key, {"attempts": 0, "passed": 0})
        ex["attempts"] += 1
        if passed:
            ex["passed"] += 1

    def record_session(self, rank, score, total, seconds):
        self.data["sessions"].append({
            "rank": rank, "score": score, "total": total,
            "seconds": int(seconds), "ts": int(time.time()),
        })

    def never_passed(self, keys):
        return [k for k in keys
                if self.data["exercises"].get(k, {}).get("passed", 0) == 0]

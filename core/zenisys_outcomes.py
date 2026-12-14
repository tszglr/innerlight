"""
Zenisys outcomes: a short, optional 1 to 10 check before and after the music,
so the founder can see from real use whether Zenisys helps people feel
calmer. This is how "it works" gets shown with numbers instead of claimed.

What is saved for each check: a random check number, the date and time, the
music lane, the rating before, the rating after, and the minutes between.
Nothing else: no name, no account, no message text, no IP address.

1 means very upset, 10 means very calm.

Runs alone (shows a summary of a file):  python zenisys_outcomes.py <file>
"""

from __future__ import annotations

import json
import secrets
import threading
import time
from typing import Dict, List, Optional

MAX_RECORDS = 50000
LANES = {"calm", "deepcalm", "lifting", "symphony_to_spa", "unknown"}


class OutcomeLog:
    def __init__(self, path: str):
        self.path = path
        self._lock = threading.Lock()

    def _load(self) -> List[dict]:
        try:
            with open(self.path) as fh:
                data = json.load(fh)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save(self, records: List[dict]) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(records[-MAX_RECORDS:], fh)
        import os
        os.replace(tmp, self.path)

    @staticmethod
    def _rating(value) -> Optional[int]:
        try:
            v = int(value)
        except (TypeError, ValueError):
            return None
        return v if 1 <= v <= 10 else None

    def start(self, before, lane: str = "unknown") -> Optional[str]:
        """Save the rating before. Returns the check number, or None if the
        rating is not 1 to 10."""
        b = self._rating(before)
        if b is None:
            return None
        lane = lane if lane in LANES else "unknown"
        check_id = secrets.token_hex(8)
        with self._lock:
            records = self._load()
            records.append({"id": check_id, "at": int(time.time()),
                            "lane": lane, "before": b, "after": None,
                            "minutes": None})
            self._save(records)
        return check_id

    def finish(self, check_id: str, after) -> bool:
        """Save the rating after, for a check started in the last 6 hours."""
        a = self._rating(after)
        if a is None or not isinstance(check_id, str) or len(check_id) != 16:
            return False
        now = int(time.time())
        with self._lock:
            records = self._load()
            for r in reversed(records):
                if r.get("id") == check_id:
                    if r.get("after") is not None or now - r["at"] > 6 * 3600:
                        return False
                    r["after"] = a
                    r["minutes"] = round((now - r["at"]) / 60.0, 1)
                    self._save(records)
                    return True
        return False

    def summary(self) -> Dict[str, object]:
        """Plain numbers for the founder."""
        with self._lock:
            records = self._load()
        done = [r for r in records if r.get("after") is not None]

        def block(rows: List[dict]) -> Dict[str, object]:
            if not rows:
                return {"pairs": 0}
            change = [r["after"] - r["before"] for r in rows]
            return {
                "pairs": len(rows),
                "average_before": round(sum(r["before"] for r in rows) / len(rows), 2),
                "average_after": round(sum(r["after"] for r in rows) / len(rows), 2),
                "average_change": round(sum(change) / len(change), 2),
                "share_calmer": round(sum(c > 0 for c in change) / len(change), 3),
                "share_same": round(sum(c == 0 for c in change) / len(change), 3),
                "share_less_calm": round(sum(c < 0 for c in change) / len(change), 3),
                "average_minutes": round(sum(r["minutes"] or 0 for r in rows) / len(rows), 1),
            }

        by_lane = {}
        for lane in sorted({r.get("lane", "unknown") for r in done}):
            by_lane[lane] = block([r for r in done if r.get("lane") == lane])
        return {
            "started": len(records),
            "finished": len(done),
            "all": block(done),
            "by_lane": by_lane,
            "note": ("1 = very upset, 10 = very calm. These are people's own "
                     "ratings with no comparison group, so they show change "
                     "while listening, not proof of cause."),
        }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python zenisys_outcomes.py <outcomes file>")
    else:
        print(json.dumps(OutcomeLog(sys.argv[1]).summary(), indent=2))

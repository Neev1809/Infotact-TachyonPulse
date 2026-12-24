"""Use find_blockers candidates including heuristic attribution. Shares are percentages of samples, never milliseconds."""
from collections import deque
from itertools import count


class Alerts:
    def __init__(self, threshold=20, consecutive=2, clear_windows=3):
        if not 0 <= threshold <= 100 or min(consecutive, clear_windows) < 1:
            raise ValueError("Invalid alert settings")
        self.threshold = threshold
        self.consecutive = consecutive
        self.clear_windows = clear_windows
        self.history = deque(maxlen=30)
        self.pending = {}
        self.active = {}
        self.ids = count(1)

    def update(self, blockers, timestamp):
        hot = {(b["leaf_function"], tuple(b["stack"])): b["percent_of_total"]
               for b in blockers if b["percent_of_total"] >= self.threshold}
        for key in self.pending.keys() - hot.keys():
            del self.pending[key]
        for key in self.active.keys() - hot.keys():
            alert = self.active[key]
            alert["quiet"] += 1
            if alert["quiet"] >= self.clear_windows:
                alert["state"] = "cleared"
                self.history.appendleft(self.active.pop(key))
        for key, percent in hot.items():
            if key not in self.active:
                hits, first = self.pending.get(key, (0, timestamp))
                if hits + 1 < self.consecutive:
                    self.pending[key] = hits + 1, first
                    continue
                self.pending.pop(key, None)
                name, stack = key
                short = stack[:2] + ("…",) + stack[-2:] if len(stack) > 4 else stack
                self.active[key] = {"id": next(self.ids), "function": name, "stack": list(short),
                                        "full_stack": list(stack), "first_seen": first, "state": "active"}
            self.active[key].update(percent=percent, last_seen=timestamp, quiet=0)
        return [dict(alert) for alert in (*self.active.values(), *self.history)]

"""Small in-process authentication throttle; use shared storage across production workers."""
from collections import deque
from threading import Lock
from time import monotonic
from fastapi import HTTPException

_attempts = {}
_lock = Lock()


def throttle(key, limit=20, window=60):
    now = monotonic()
    with _lock:
        for k in list(_attempts):
            if not _attempts[k] or _attempts[k][-1] <= now - window:
                del _attempts[k]
        if key not in _attempts and len(_attempts) >= 10000:
            raise HTTPException(429, "Too many requests. Try again in a minute.")
        queue = _attempts.setdefault(key, deque())
        while queue and queue[0] <= now - window:
            queue.popleft()
        if len(queue) >= limit:
            raise HTTPException(429, "Too many attempts. Try again in a minute.")
        queue.append(now)

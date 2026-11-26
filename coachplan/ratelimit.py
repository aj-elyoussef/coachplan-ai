"""A small in-memory rate limiter to protect your API credit."""
import threading
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, window_seconds=60, clock=time.monotonic):
        self.window = window_seconds
        self.clock = clock
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key, limit):
        now = self.clock()
        with self.lock:
            hits = self.hits[key]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True

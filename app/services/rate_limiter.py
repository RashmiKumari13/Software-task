import asyncio
import time
from collections import defaultdict, deque
from typing import Dict, Deque, Tuple
from app.config import settings


class SlidingWindowRateLimiter:
    """
    In-memory Sliding Window Rate Limiter per Client IP.
    """

    def __init__(
        self,
        max_requests: int = settings.RATE_LIMIT_MAX_REQUESTS,
        window_seconds: int = settings.RATE_LIMIT_WINDOW_SECONDS,
    ):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def is_rate_limited(self, client_ip: str) -> Tuple[bool, int, int]:
        """
        Check if client_ip exceeds rate limit.
        Returns: (is_limited: bool, remaining_requests: int, reset_after_seconds: int)
        """
        async with self._lock:
            now = time.time()
            cutoff = now - self.window_seconds
            user_queue = self._requests[client_ip]

            # Remove timestamps outside window
            while user_queue and user_queue[0] < cutoff:
                user_queue.popleft()

            current_count = len(user_queue)

            if current_count >= self.max_requests:
                # Calculate reset time
                oldest_timestamp = user_queue[0]
                reset_after = max(1, int(oldest_timestamp + self.window_seconds - now))
                return True, 0, reset_after

            # Record request
            user_queue.append(now)
            remaining = self.max_requests - (current_count + 1)
            return False, remaining, self.window_seconds


rate_limiter = SlidingWindowRateLimiter()

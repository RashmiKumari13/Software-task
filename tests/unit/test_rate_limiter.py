import pytest
from app.services.rate_limiter import SlidingWindowRateLimiter


@pytest.mark.asyncio
async def test_rate_limiter_allows_under_limit():
    limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=10)
    ip = "192.168.1.100"

    is_limited, rem1, _ = await limiter.is_rate_limited(ip)
    assert not is_limited
    assert rem1 == 2

    is_limited, rem2, _ = await limiter.is_rate_limited(ip)
    assert not is_limited
    assert rem2 == 1

    is_limited, rem3, _ = await limiter.is_rate_limited(ip)
    assert not is_limited
    assert rem3 == 0

    # 4th request should be limited
    is_limited, rem4, reset_sec = await limiter.is_rate_limited(ip)
    assert is_limited
    assert rem4 == 0
    assert reset_sec > 0

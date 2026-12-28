import threading
import time
from collections import defaultdict, deque
from functools import wraps
from flask import current_app, jsonify, request

_LOCK = threading.Lock()
_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    with _LOCK:
        _BUCKETS.clear()


def rate_limit(max_requests: int = 20, window_seconds: int = 60, config_key: str | None = None):
    """Sliding-window in-memory rate limiter keyed by client IP and endpoint."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_app.config.get("RATE_LIMIT_ENABLED", True):
                return fn(*args, **kwargs)

            limit = max_requests
            if config_key and config_key in current_app.config:
                limit = int(current_app.config[config_key])

            client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "local").split(",")[0].strip()
            bucket_key = f"{request.endpoint}:{client_ip}"
            now = time.monotonic()
            cutoff = now - window_seconds

            with _LOCK:
                q = _BUCKETS[bucket_key]
                while q and q[0] <= cutoff:
                    q.popleft()
                if len(q) >= limit:
                    retry_after = max(1, int(window_seconds - (now - q[0])))
                    resp = jsonify({"error": "Too many requests. Please try again shortly.", "retry_after_seconds": retry_after})
                    resp.status_code = 429
                    resp.headers["Retry-After"] = str(retry_after)
                    return resp
                q.append(now)

            return fn(*args, **kwargs)

        return wrapper

    return decorator

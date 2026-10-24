"""Login with the one app password: a signed session cookie and a brake on failed attempts.

The cookie value is `<expiry-unix>.<hmac-sha256-hex>`. The key is derived from `APP_PASSWORD`, so no extra
secret is needed and changing the password logs everyone out.
"""

import hashlib
import hmac
import time
from collections import deque
from collections.abc import Callable

SESSION_COOKIE = "questgame_session"
SESSION_MAX_AGE_S = 30 * 24 * 60 * 60  # 30 days

LOGIN_MAX_FAILURES = 10
LOGIN_WINDOW_S = 60.0


def _key(password: str) -> bytes:
    return hashlib.sha256(f"questgame-session:{password}".encode()).digest()


def _sign(expires: int, password: str) -> str:
    return hmac.new(_key(password), str(expires).encode(), hashlib.sha256).hexdigest()


def make_session_token(password: str, now: float | None = None) -> str:
    """A session token valid for `SESSION_MAX_AGE_S` seconds from `now`."""
    expires = int(now if now is not None else time.time()) + SESSION_MAX_AGE_S
    return f"{expires}.{_sign(expires, password)}"


def verify_session_token(token: str | None, password: str, now: float | None = None) -> bool:
    """True if the token was signed with this password and has not expired."""
    if not token or not password:
        return False
    expires_text, sep, signature = token.partition(".")
    if not sep or not expires_text.isdigit():
        return False
    expires = int(expires_text)
    if not hmac.compare_digest(signature, _sign(expires, password)):
        return False
    return expires > (now if now is not None else time.time())


def check_password(given: str, password: str) -> bool:
    """Constant-time comparison of the given password with the app password."""
    return bool(password) and hmac.compare_digest(given.encode(), password.encode())


class LoginThrottle:
    """At most `max_failures` failed logins per `window_s` seconds, for all clients together, in memory.

    A limit per IP does not work well behind Traefik, and there is only one user.
    """

    def __init__(
        self,
        max_failures: int = LOGIN_MAX_FAILURES,
        window_s: float = LOGIN_WINDOW_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_failures = max_failures
        self.window_s = window_s
        self._clock = clock
        self._failures: deque[float] = deque()

    def _prune(self) -> None:
        cutoff = self._clock() - self.window_s
        while self._failures and self._failures[0] <= cutoff:
            self._failures.popleft()

    def blocked(self) -> bool:
        """True once `max_failures` failures happened within the window."""
        self._prune()
        return len(self._failures) >= self.max_failures

    def record_failure(self) -> None:
        self._failures.append(self._clock())

    def reset(self) -> None:
        self._failures.clear()


login_throttle = LoginThrottle()

"""Login as admin (the one app password) or as player (the code of a communicator): a signed session cookie
with a role, and brakes on failed attempts.

The cookie value is `<expiry-unix>.<role>.<player_id>.<hmac-sha256-hex>`, role `admin` (player_id 0) or
`player`; the hmac signs expiry, role and player_id. A cookie from before the roles (`<expiry-unix>.<hmac>`)
counts as admin until it expires. The key is derived from `APP_PASSWORD`, so no extra secret is needed and
changing the password logs everyone out. With an empty password (local development) the key works the same
way.
"""

import hashlib
import hmac
import time
from collections import deque
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from enum import StrEnum

SESSION_COOKIE = "questgame_session"
SESSION_MAX_AGE_S = 30 * 24 * 60 * 60  # 30 days

LOGIN_MAX_FAILURES = 10
LOGIN_WINDOW_S = 60.0


def _key(password: str) -> bytes:
    return hashlib.sha256(f"questgame-session:{password}".encode()).digest()


def _sign(message: str, password: str) -> str:
    return hmac.new(_key(password), message.encode(), hashlib.sha256).hexdigest()


class Role(StrEnum):
    ADMIN = "admin"
    PLAYER = "player"


@dataclass(frozen=True)
class Session:
    """Who is logged in: the admin (player_id 0) or a player."""

    role: Role
    player_id: int = 0

    @property
    def is_admin(self) -> bool:
        return self.role is Role.ADMIN


ADMIN_SESSION = Session(Role.ADMIN)


def make_session_token(
    password: str, role: Role = Role.ADMIN, player_id: int = 0, now: float | None = None
) -> str:
    """A session token for `role`, valid for `SESSION_MAX_AGE_S` seconds from `now` (player_id 0: admin)."""
    expires = int(now if now is not None else time.time()) + SESSION_MAX_AGE_S
    if role is Role.ADMIN:
        player_id = 0
    message = f"{expires}.{role.value}.{player_id}"
    return f"{message}.{_sign(message, password)}"


def read_session(token: str | None, password: str, now: float | None = None) -> Session | None:
    """The session in the token if it was signed with this password and has not expired; else None.

    An old token without a role (`<expiry>.<hmac>`) is an admin session. The empty password (local
    development) is a valid key too; whether a session is needed at all is up to the caller
    (`app/api/deps.py`).
    """
    if not token:
        return None
    parts = token.split(".")
    if len(parts) == 2:  # before the roles (sprint 1-4): admin
        expires_text, signature = parts
        session = ADMIN_SESSION
    elif len(parts) == 4:
        expires_text, role_text, player_text, signature = parts
        if role_text not in {role.value for role in Role} or not player_text.isdigit():
            return None
        session = Session(Role(role_text), int(player_text))
        if session.is_admin and session.player_id != 0:
            return None
    else:
        return None
    if not expires_text.isdigit():
        return None
    message = token.rpartition(".")[0]
    if not hmac.compare_digest(signature, _sign(message, password)):
        return None
    if int(expires_text) <= (now if now is not None else time.time()):
        return None
    return session


def verify_session_token(token: str | None, password: str, now: float | None = None) -> bool:
    """True if the token was signed with this (non-empty) password and has not expired, for any role."""
    return bool(password) and read_session(token, password, now) is not None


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


class KeyedThrottle:
    """A LoginThrottle per key, e.g. per communicator (`device_id`) for the player login: 10 wrong codes per
    minute for one communicator block only that one."""

    def __init__(
        self,
        max_failures: int = LOGIN_MAX_FAILURES,
        window_s: float = LOGIN_WINDOW_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_failures = max_failures
        self.window_s = window_s
        self._clock = clock
        self._throttles: dict[Hashable, LoginThrottle] = {}

    def blocked(self, key: Hashable) -> bool:
        return key in self._throttles and self._throttles[key].blocked()

    def record_failure(self, key: Hashable) -> None:
        if key not in self._throttles:
            self._throttles[key] = LoginThrottle(self.max_failures, self.window_s, self._clock)
        self._throttles[key].record_failure()

    def reset(self) -> None:
        self._throttles.clear()


# The brake on wrong codes per communicator (POST /auth/player-login)
player_login_throttle = KeyedThrottle()

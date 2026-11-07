from pydantic import BaseModel, ConfigDict, Field

from app.core.security import Role


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(max_length=200)


class AuthStatus(BaseModel):
    """`auth_enabled` false: no password set (development); without a cookie you are then the admin."""

    authenticated: bool
    auth_enabled: bool
    role: Role | None = Field(description="admin of player; null als je niet ingelogd bent")

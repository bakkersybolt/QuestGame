from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(max_length=200)


class AuthStatus(BaseModel):
    """`auth_enabled` false: no password set (development), everything is open."""

    authenticated: bool
    auth_enabled: bool

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


@dataclass(frozen=True)
class LocalUserContext:
    """Single-user local context returned by the auth extension point."""

    user_id: str = "local-user"
    display_name: str = "Local Reviewer"
    role: str = "owner"


class AuthExtensionMiddleware(BaseHTTPMiddleware):
    """
    Clean extension point for future authentication (JWT / OIDC / session).
    For this single-user local version, attaches a local user context on request.state
    without requiring login UI or credentials.
    """

    async def dispatch(self, request: Request, call_next):
        request.state.user = LocalUserContext()
        return await call_next(request)


def get_current_user(request: Request) -> LocalUserContext:
    return getattr(request.state, "user", LocalUserContext())

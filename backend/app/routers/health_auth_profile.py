"""Thin FastAPI router for health, auth lockout guard, and user profile."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from backend.app.core.config import Settings, get_settings
from backend.app.core.dependencies import (
    enforce_rate_limit,
    get_client_ip,
    get_current_user,
    get_lockout_tracker,
)
from backend.app.core.exceptions import ValidationError
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.core.lockout import LoginLockoutTracker
from backend.app.repositories.profile_repository import ProfileRepository
from backend.app.repositories.supabase_client import SupabaseClientFactory
from backend.app.schemas.common import HealthResponse
from backend.app.schemas.profile import (
    LoginCheckDTO,
    ProfileDTO,
    ProfileUpdateDTO,
)


router = APIRouter(tags=["foundation"])
_AUTH_RATE_DEP = Depends(enforce_rate_limit(scope="auth", limit=10))


def get_profile_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProfileRepository:
    """Build ProfileRepository bound to request-scoped Settings."""
    return ProfileRepository(factory=SupabaseClientFactory(settings))


@router.get("/health", response_model=HealthResponse)
def health(
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    """Return service liveness indicator."""
    return HealthResponse(status="ok", service=settings.app_name)


@router.post("/auth/precheck", dependencies=[_AUTH_RATE_DEP])
def precheck_login(
    payload: LoginCheckDTO,
    request: Request,
    lockout: Annotated[LoginLockoutTracker, Depends(get_lockout_tracker)],
) -> dict[str, bool]:
    """Check whether an email+IP pair is currently locked out."""
    key = LoginLockoutTracker.build_key(payload.email, get_client_ip(request))
    lockout.assert_not_locked(key)
    return {"allowed": True}


@router.post("/auth/login-failure", dependencies=[_AUTH_RATE_DEP])
def record_login_failure(
    payload: LoginCheckDTO,
    request: Request,
    lockout: Annotated[LoginLockoutTracker, Depends(get_lockout_tracker)],
) -> dict[str, bool]:
    """Record a failed login attempt and enforce 15-min lockout at 5 hits."""
    key = LoginLockoutTracker.build_key(payload.email, get_client_ip(request))
    lockout.record_failure(key)
    lockout.assert_not_locked(key)
    return {"recorded": True}


@router.get("/profile", response_model=ProfileDTO)
def get_my_profile(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    repo: Annotated[ProfileRepository, Depends(get_profile_repository)],
) -> ProfileDTO:
    """Return the verified caller's own profile via RLS-enforced client."""
    row = repo.get_profile(raw_jwt=user.raw_jwt, user_id=user.user_id)
    return ProfileDTO(**row)


@router.patch("/profile", response_model=ProfileDTO)
def update_my_profile(
    payload: ProfileUpdateDTO,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    repo: Annotated[ProfileRepository, Depends(get_profile_repository)],
) -> ProfileDTO:
    """Update the verified caller's display name or allowlisted avatar."""
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise ValidationError("At least one profile field must be provided.")
    row = repo.update_profile(
        raw_jwt=user.raw_jwt, user_id=user.user_id, updates=updates
    )
    return ProfileDTO(**row)

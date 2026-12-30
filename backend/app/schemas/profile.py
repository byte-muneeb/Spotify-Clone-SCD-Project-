"""Strict Pydantic v2 schemas for auth lockout and user profile APIs."""

from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from backend.app.core.exceptions import ValidationError
from backend.app.core.url_validator import UrlValidator
from backend.app.schemas.common import StrictSchema


_URL_VALIDATOR = UrlValidator()


class ProfileDTO(StrictSchema):
    """Serialized user profile returned to authenticated callers."""

    id: UUID
    email: str
    display_name: str
    avatar_url: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProfileUpdateDTO(StrictSchema):
    """Validated payload for updating own profile display name or avatar."""

    display_name: str | None = Field(
        default=None, min_length=2, max_length=50
    )
    avatar_url: str | None = Field(default=None, max_length=500)

    @field_validator("avatar_url")
    @classmethod
    def validate_avatar_url(cls, value: str | None) -> str | None:
        """Validate optional avatar URL against the HTTPS SSRF allowlist.

        Args:
            value (str | None): Candidate avatar URL or None.

        Returns:
            str | None: Validated HTTPS URL or None.

        Raises:
            ValueError: If URL fails allowlist or HTTPS checks.
        """
        if value is None:
            return None
        try:
            return _URL_VALIDATOR.validate_https_url(value)
        except ValidationError as exc:
            raise ValueError(exc.message) from exc


class LoginCheckDTO(StrictSchema):
    """Payload for login precheck and failed-attempt lockout endpoints."""

    email: str = Field(min_length=3, max_length=254)

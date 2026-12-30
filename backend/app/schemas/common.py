"""Base strict Pydantic v2 schema and shared API response DTOs."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class StrictSchema(BaseModel):
    """Base DTO forbidding extra keys and stripping string whitespace."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class ErrorResponse(StrictSchema):
    """Standard sanitized error response payload."""

    error_code: str
    message: str


class HealthResponse(StrictSchema):
    """Health check response payload."""

    status: Literal["ok"] = "ok"
    service: str

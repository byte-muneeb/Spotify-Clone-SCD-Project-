"""Thin FastAPI router for live search, lazy-cache, and search history."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from backend.app.core.dependencies import (
    enforce_rate_limit,
    get_current_user,
)
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.domain.fp_models import FilterSpec
from backend.app.repositories.search_history_repo import (
    SearchHistoryRepository,
)
from backend.app.routers.wiring import get_history_repo, get_search_service
from backend.app.schemas.search import (
    LazyCacheTrackDTO,
    SearchHistoryItemDTO,
    SearchQueryParams,
)
from backend.app.schemas.track import TrackDTO, TrackListDTO
from backend.app.services.search_service import SearchService

router = APIRouter(tags=["search"])
_SEARCH_RATE = Depends(enforce_rate_limit(scope="search", limit=30))


@router.get(
    "/search",
    response_model=TrackListDTO,
    dependencies=[_SEARCH_RATE],
)
def search_tracks(
    params: Annotated[SearchQueryParams, Query()],
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[SearchService, Depends(get_search_service)],
) -> TrackListDTO:
    """Search catalog and live providers with FP filters and rate limit."""
    spec = FilterSpec(
        query=params.q,
        genre=params.genre,
        mood=params.mood,
        provider=params.provider,
        max_duration_ms=params.max_duration_ms,
    )
    tracks, used, degraded = service.search(user, spec, params.limit)
    return TrackListDTO(
        tracks=[TrackDTO.from_entity(t) for t in tracks],
        provider_used=used,
        degraded=degraded,
    )


@router.post("/tracks/lazy-cache", response_model=TrackDTO)
def lazy_cache_track(
    payload: LazyCacheTrackDTO,
    _user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    service: Annotated[SearchService, Depends(get_search_service)],
) -> TrackDTO:
    """Insert-only cache of a validated live track into public.tracks."""
    saved = service.lazy_cache_track(payload.to_entity())
    return TrackDTO.from_entity(saved)


@router.get("/search/history", response_model=list[SearchHistoryItemDTO])
def list_search_history(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    repo: Annotated[SearchHistoryRepository, Depends(get_history_repo)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[SearchHistoryItemDTO]:
    """Return the authenticated caller's recent search history entries."""
    rows = repo.list_recent(user.raw_jwt, limit)
    return [SearchHistoryItemDTO(**row) for row in rows]


@router.delete(
    "/search/history/{entry_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_search_history_item(
    entry_id: UUID,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    repo: Annotated[SearchHistoryRepository, Depends(get_history_repo)],
) -> None:
    """Delete a single search history entry owned by the caller."""
    repo.delete_entry(user.raw_jwt, entry_id)


@router.delete("/search/history", status_code=status.HTTP_204_NO_CONTENT)
def clear_search_history(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    repo: Annotated[SearchHistoryRepository, Depends(get_history_repo)],
) -> None:
    """Clear all search history entries owned by the caller."""
    repo.clear_all(user.raw_jwt, user.user_id)

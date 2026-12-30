"""Thin FastAPI router for discovery home, browse, artist, album, similar."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from backend.app.core.dependencies import get_current_user
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.domain.fp_models import FilterSpec
from backend.app.routers.wiring import get_catalog_facade
from backend.app.schemas.discovery import (
    AlbumPageDTO,
    ArtistPageDTO,
    BrowseQueryParams,
    HomeShelvesDTO,
    TrackMetricsDTO,
)
from backend.app.schemas.track import TrackDTO, TrackListDTO
from backend.app.services.catalog_facade import CatalogFacade

router = APIRouter(prefix="/discovery", tags=["discovery"])


@router.get("/home", response_model=HomeShelvesDTO)
def get_home_shelves(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    facade: Annotated[CatalogFacade, Depends(get_catalog_facade)],
) -> HomeShelvesDTO:
    """Return personalized Home shelves for the authenticated caller."""
    return HomeShelvesDTO.from_entity(facade.get_home_shelves(user.raw_jwt))


@router.get("/browse", response_model=TrackListDTO)
def browse_catalog(
    params: Annotated[BrowseQueryParams, Query()],
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    facade: Annotated[CatalogFacade, Depends(get_catalog_facade)],
) -> TrackListDTO:
    """Browse tracks by genre and optional mood with pagination."""
    spec = FilterSpec(genre=params.genre, mood=params.mood)
    tracks, used = facade.browse(
        spec, params.limit, params.offset, user.raw_jwt
    )
    return TrackListDTO(
        tracks=[TrackDTO.from_entity(t) for t in tracks],
        provider_used=used,
        degraded=(used == "degraded"),
    )


@router.get("/artists/{artist_name}", response_model=ArtistPageDTO)
def get_artist_page(
    artist_name: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    facade: Annotated[CatalogFacade, Depends(get_catalog_facade)],
) -> ArtistPageDTO:
    """Return ranked tracks and aggregated metrics for an artist."""
    tracks, metrics = facade.get_artist_page(artist_name, user.raw_jwt)
    return ArtistPageDTO(
        artist_name=artist_name,
        tracks=[TrackDTO.from_entity(t) for t in tracks],
        metrics=TrackMetricsDTO.from_entity(metrics),
    )


@router.get("/albums/{album_id}", response_model=AlbumPageDTO)
def get_album_page(
    album_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    facade: Annotated[CatalogFacade, Depends(get_catalog_facade)],
) -> AlbumPageDTO:
    """Return ranked tracks and aggregated metrics for an album."""
    tracks, metrics = facade.get_album_page(album_id, user.raw_jwt)
    return AlbumPageDTO(
        album_id=album_id,
        tracks=[TrackDTO.from_entity(t) for t in tracks],
        metrics=TrackMetricsDTO.from_entity(metrics),
    )


@router.get(
    "/tracks/{provider}/{provider_track_id}/similar",
    response_model=TrackListDTO,
)
def get_similar_tracks(
    provider: Literal["audius", "jamendo"],
    provider_track_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    facade: Annotated[CatalogFacade, Depends(get_catalog_facade)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> TrackListDTO:
    """Return tracks similar to a cached seed track."""
    tracks = facade.similar_tracks(
        provider, provider_track_id, limit, user.raw_jwt
    )
    return TrackListDTO(tracks=[TrackDTO.from_entity(t) for t in tracks])

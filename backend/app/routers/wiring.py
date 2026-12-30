"""FastAPI dependency providers wiring Sprint 3 services and repos."""

from typing import Annotated

from fastapi import Depends

from backend.app.core.config import Settings, get_settings
from backend.app.repositories.catalog_queries import CatalogQueryRepository
from backend.app.repositories.search_history_repo import (
    SearchHistoryRepository,
)
from backend.app.repositories.supabase_client import SupabaseClientFactory
from backend.app.repositories.track_repository import TrackRepository
from backend.app.services.audius_provider import AudiusProvider
from backend.app.services.catalog_facade import CatalogFacade
from backend.app.services.jamendo_provider import JamendoProvider
from backend.app.services.recommendation_service import RecommendationService
from backend.app.services.resilient_provider import ResilientMusicProvider
from backend.app.services.search_service import SearchService


def _build_provider(settings: Settings) -> ResilientMusicProvider:
    """Compose primary Audius and fallback Jamendo resilient provider."""
    primary = AudiusProvider(app_name=settings.audius_app_name)
    fallback = JamendoProvider(client_id=settings.jamendo_client_id)
    return ResilientMusicProvider(primary=primary, fallback=fallback)


def get_history_repo(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SearchHistoryRepository:
    """Build SearchHistoryRepository bound to request-scoped Settings."""
    return SearchHistoryRepository(SupabaseClientFactory(settings))


def get_search_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SearchService:
    """Build SearchService with resilient provider and RLS repositories."""
    factory = SupabaseClientFactory(settings)
    return SearchService(
        provider=_build_provider(settings),
        track_repo=TrackRepository(factory),
        history_repo=SearchHistoryRepository(factory),
        app_name=settings.audius_app_name,
    )


def get_catalog_facade(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CatalogFacade:
    """Build CatalogFacade composing repos, recommender, and provider."""
    factory = SupabaseClientFactory(settings)
    return CatalogFacade(
        track_repo=TrackRepository(factory),
        query_repo=CatalogQueryRepository(factory),
        recommender=RecommendationService(),
        provider=_build_provider(settings),
    )

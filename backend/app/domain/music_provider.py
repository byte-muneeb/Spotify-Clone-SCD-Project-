"""Abstract MusicProvider contract for polymorphic streaming sources."""

from abc import ABC, abstractmethod

from backend.app.domain.track_entity import TrackEntity


class MusicProvider(ABC):
    """Abstract base class defining the streaming music provider contract."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return unique lowercase provider slug (e.g., 'audius')."""

    @abstractmethod
    def search_tracks(self, query: str, limit: int = 20) -> list[TrackEntity]:
        """Search provider catalog and return validated TrackEntity items.

        Args:
            query (str): Non-empty search keywords.
            limit (int): Maximum tracks to return (1..50).

        Returns:
            list[TrackEntity]: Normalized, SSRF-validated tracks.
        """

    @abstractmethod
    def fetch_trending(self, genre: str, limit: int = 20) -> list[TrackEntity]:
        """Fetch trending tracks for a genre or overall catalog.

        Args:
            genre (str): Genre label such as 'Electronic' or 'Rock'.
            limit (int): Maximum tracks to return (1..50).

        Returns:
            list[TrackEntity]: Normalized, SSRF-validated tracks.
        """

    @abstractmethod
    def resolve_stream_url(self, provider_track_id: str) -> str:
        """Resolve canonical validated HTTPS audio stream URL for a track.

        Args:
            provider_track_id (str): Provider-specific track ID.

        Returns:
            str: Validated HTTPS audio streaming URL.
        """

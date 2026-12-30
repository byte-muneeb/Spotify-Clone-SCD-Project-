"""Concurrent checkpointed CLI seeder for Supabase public.tracks catalog."""

import argparse
from pathlib import Path
import sys

import httpx

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# pylint: disable=wrong-import-position
from backend.app.core.config import get_settings  # noqa: E402
from backend.app.core.logging_config import configure_logging  # noqa: E402
from backend.app.repositories.supabase_client import (  # noqa: E402
    SupabaseClientFactory,
)
from backend.app.repositories.track_repository import (  # noqa: E402
    TrackRepository,
)
from backend.app.services.audius_provider import AudiusProvider  # noqa: E402
from backend.app.services.jamendo_provider import JamendoProvider  # noqa: E402
from backend.app.services.resilient_provider import (  # noqa: E402
    ResilientMusicProvider,
)
from backend.app.services.seed_service import (  # noqa: E402
    DEFAULT_SEED_GENRES,
    CatalogSeedService,
    SeedOptions,
)
from tools.seed_checkpoint import (  # noqa: E402
    DEFAULT_CHECKPOINT_PATH,
    SeedCheckpointManager,
)


def build_arg_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for catalog seeding."""
    parser = argparse.ArgumentParser(
        description="Seed Audius/Jamendo tracks into Supabase public.tracks."
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit-per-genre", type=int, default=12)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--genres", default=",".join(DEFAULT_SEED_GENRES))
    return parser


def run_seed(
    options: SeedOptions,
    genres: tuple[str, ...] = DEFAULT_SEED_GENRES,
    checkpoint_path: Path = DEFAULT_CHECKPOINT_PATH,
) -> dict[str, int]:
    """Wire resilient provider, repository, checkpoint, and execute seeding."""
    settings = get_settings()
    configure_logging(settings.log_level)
    repo = (
        None
        if options.dry_run
        else TrackRepository(factory=SupabaseClientFactory(settings))
    )
    with httpx.Client(timeout=8.0, follow_redirects=False) as http:
        resilient = ResilientMusicProvider(
            primary=AudiusProvider(settings.audius_app_name, http_client=http),
            fallback=JamendoProvider(
                settings.jamendo_client_id, http_client=http
            ),
        )
        service = CatalogSeedService(
            provider=resilient,
            track_repo=repo,
            checkpoint=SeedCheckpointManager(checkpoint_path=checkpoint_path),
        )
        return service.seed_genres(genres=genres, options=options)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point printing per-genre seed summary."""
    args = build_arg_parser().parse_args(argv)
    genres = tuple(g.strip() for g in args.genres.split(",") if g.strip())
    opts = SeedOptions(
        per_genre=max(1, min(args.limit_per_genre, 50)),
        dry_run=bool(args.dry_run),
        resume=not bool(args.no_resume),
    )
    counts = run_seed(options=opts, genres=genres)
    mode = "DRY-RUN" if opts.dry_run else "LIVE-SEED"
    print(
        f"[{mode}] Seeded/validated {sum(counts.values())} tracks "
        f"across {len(counts)} genres:"
    )
    for genre, count in sorted(counts.items()):
        print(f"  - {genre}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

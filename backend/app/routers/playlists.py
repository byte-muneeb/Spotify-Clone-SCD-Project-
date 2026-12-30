"""Thin FastAPI router for playlist CRUD, reordering, and undo/redo."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from backend.app.core.dependencies import (
    get_current_user,
    get_playlist_service,
)
from backend.app.core.exceptions import ValidationError
from backend.app.core.jwt_verifier import AuthenticatedUser
from backend.app.schemas.library import (
    PlaylistCreateDTO,
    PlaylistDTO,
    PlaylistReorderDTO,
    PlaylistTrackAddDTO,
    PlaylistUpdateDTO,
)
from backend.app.services.playlist_service import PlaylistService

router = APIRouter(prefix="/playlists", tags=["playlists"])
_U = Annotated[AuthenticatedUser, Depends(get_current_user)]
_S = Annotated[PlaylistService, Depends(get_playlist_service)]


@router.get("", response_model=list[PlaylistDTO])
def list_playlists(user: _U, svc: _S) -> list[PlaylistDTO]:
    """List playlists visible to the authenticated caller."""
    return [PlaylistDTO(**row) for row in svc.list_mine(user)]


@router.get("/{pid}", response_model=PlaylistDTO)
def get_playlist(pid: UUID, user: _U, svc: _S) -> PlaylistDTO:
    """Return one playlist and its ordered tracks."""
    return PlaylistDTO(**svc.get_playlist(user, pid))


@router.post("", response_model=PlaylistDTO, status_code=201)
def create_playlist(
    payload: PlaylistCreateDTO, user: _U, svc: _S
) -> PlaylistDTO:
    """Create a new playlist owned by the verified caller."""
    return PlaylistDTO(**svc.create(user, payload.model_dump()))


@router.patch("/{pid}", response_model=PlaylistDTO)
def update_playlist(
    pid: UUID, payload: PlaylistUpdateDTO, user: _U, svc: _S
) -> PlaylistDTO:
    """Update playlist metadata for the verified owner."""
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise ValidationError("At least one playlist field must be provided.")
    return PlaylistDTO(**svc.update(user, pid, updates))


@router.delete("/{pid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_playlist(pid: UUID, user: _U, svc: _S) -> None:
    """Delete a playlist owned by the verified caller."""
    svc.delete(user, pid)


@router.post("/{pid}/tracks", response_model=PlaylistDTO)
def add_track(
    pid: UUID, payload: PlaylistTrackAddDTO, user: _U, svc: _S
) -> PlaylistDTO:
    """Append a track to a playlist and record an undoable command."""
    return PlaylistDTO(**svc.add_track(user, pid, payload.track_id))


@router.delete("/{pid}/tracks/{track_id}", response_model=PlaylistDTO)
def remove_track(
    pid: UUID, track_id: UUID, user: _U, svc: _S
) -> PlaylistDTO:
    """Remove a track from a playlist while keeping contiguous positions."""
    return PlaylistDTO(**svc.remove_track(user, pid, track_id))


@router.put("/{pid}/reorder", response_model=PlaylistDTO)
def reorder_playlist(
    pid: UUID, payload: PlaylistReorderDTO, user: _U, svc: _S
) -> PlaylistDTO:
    """Move a track to a new index and record an undoable command."""
    return PlaylistDTO(
        **svc.reorder(user, pid, payload.from_index, payload.to_index)
    )


@router.post("/{pid}/undo", response_model=PlaylistDTO)
def undo_playlist(pid: UUID, user: _U, svc: _S) -> PlaylistDTO:
    """Undo the most recent edit on a playlist."""
    return PlaylistDTO(**svc.undo(user, pid))


@router.post("/{pid}/redo", response_model=PlaylistDTO)
def redo_playlist(pid: UUID, user: _U, svc: _S) -> PlaylistDTO:
    """Redo the most recently undone edit on a playlist."""
    return PlaylistDTO(**svc.redo(user, pid))

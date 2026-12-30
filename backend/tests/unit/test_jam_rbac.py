"""Unit tests for Jam Room RBAC policy and cryptographic room codes."""

import re
import unittest

from backend.app.core.exceptions import AuthorizationError
from backend.app.domain.jam_rbac import (
    JamRbacPolicy,
    JamRole,
    JamSyncSnapshot,
    RoomCodeGenerator,
)


class TestJamRbac(unittest.TestCase):
    """Verify room code alphabet, RBAC permissions, and snapshot model."""

    def test_room_code_generator_format_and_entropy(self) -> None:
        """Generated room codes match ^[A-Z2-9]{8}$ and are distinct."""
        codes = {RoomCodeGenerator.generate() for _ in range(30)}
        self.assertGreaterEqual(len(codes), 28)
        for code in codes:
            self.assertRegex(code, re.compile(r"^[A-Z2-9]{8}$"))

    def test_playback_permissions_by_role(self) -> None:
        """HOST and CO_HOST can control playback; LISTENER gets 403."""
        JamRbacPolicy.assert_can_control_playback(JamRole.HOST)
        JamRbacPolicy.assert_can_control_playback(JamRole.CO_HOST)
        with self.assertRaises(AuthorizationError):
            JamRbacPolicy.assert_can_control_playback(JamRole.LISTENER)

    def test_host_only_management_permissions(self) -> None:
        """Only HOST can change roles, kick members, or toggle queue."""
        JamRbacPolicy.assert_is_host(JamRole.HOST)
        for role in (JamRole.CO_HOST, JamRole.LISTENER):
            with self.assertRaises(AuthorizationError):
                JamRbacPolicy.assert_is_host(role)

    def test_queue_add_respects_allow_guest_queue(self) -> None:
        """Listeners can enqueue only when allow_guest_queue is True."""
        JamRbacPolicy.assert_can_add_queue(JamRole.LISTENER, True)
        JamRbacPolicy.assert_can_add_queue(JamRole.HOST, False)
        JamRbacPolicy.assert_can_add_queue(JamRole.CO_HOST, False)
        with self.assertRaises(AuthorizationError):
            JamRbacPolicy.assert_can_add_queue(JamRole.LISTENER, False)

    def test_sync_snapshot_expected_position(self) -> None:
        """Playing snapshot advances by elapsed seconds; paused stays flat."""
        playing = JamSyncSnapshot(
            room_id="r1",
            room_code="ABCD2345",
            current_track_id="t1",
            is_playing=True,
            position_sec=10.0,
            server_timestamp=1000.0,
        )
        self.assertAlmostEqual(playing.expected_position(1002.5), 12.5)
        paused = JamSyncSnapshot(
            room_id="r1",
            room_code="ABCD2345",
            current_track_id="t1",
            is_playing=False,
            position_sec=10.0,
            server_timestamp=1000.0,
        )
        self.assertAlmostEqual(paused.expected_position(1050.0), 10.0)


if __name__ == "__main__":
    unittest.main()

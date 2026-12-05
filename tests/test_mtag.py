"""Automated smoke tests for Mtag core modules."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from mtag.config import Settings
from mtag.overlay import draw_hud, draw_minecraft_nametag, draw_tracking_box
from mtag.tracker import FaceBox, FaceTracker


class TestMtag(unittest.TestCase):
    def test_settings_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "config.json"
            original = Settings(
                nametag="itsF4LCON",
                camera_index=1,
                mirror=False,
                show_tracking_box=False,
                nametag_offset_y=45,
                smoothing=0.5,
            )
            original.save(cfg_path)
            loaded = Settings.load(cfg_path)
            self.assertEqual(loaded, original)

    def test_settings_defaults_created_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "missing.json"
            loaded = Settings.load(cfg_path)
            self.assertTrue(cfg_path.exists())
            self.assertEqual(loaded.nametag, "Steve")

    def test_face_tracker_initializes_and_handles_blank_frame(self) -> None:
        tracker = FaceTracker(smoothing=0.35, max_missed_frames=5)
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        result = tracker.update(blank)
        self.assertIsNone(result)

    def test_overlay_rendering_modifies_frame_without_errors(self) -> None:
        frame = np.full((720, 1280, 3), 100, dtype=np.uint8)
        before = frame.copy()
        face = FaceBox(x=540, y=260, w=200, h=200)
        settings = Settings(nametag="itsF4LCON")

        draw_tracking_box(frame, face)
        draw_minecraft_nametag(frame, face, settings.nametag, offset_y=settings.nametag_offset_y)
        draw_hud(frame, settings, tracking_active=True)

        self.assertFalse(np.array_equal(before, frame))


if __name__ == "__main__":
    unittest.main()

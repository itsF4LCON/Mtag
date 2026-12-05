"""Main webcam capture, face tracking, and nametag overlay loop."""

from __future__ import annotations

import platform
from pathlib import Path

import cv2

from mtag.config import DEFAULT_CONFIG_PATH, Settings
from mtag.overlay import draw_hud, draw_minecraft_nametag, draw_tracking_box
from mtag.settings_ui import open_settings_dialog
from mtag.tracker import FaceTracker

WINDOW_TITLE = "Mtag - Webcam Face Tracking"


def _open_camera(camera_index: int, width: int, height: int) -> cv2.VideoCapture:
    """Open a webcam with fast backend selection on Windows and sensible fallback."""
    cap: cv2.VideoCapture
    if platform.system() == "Windows":
        cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(camera_index)
    else:
        cap = cv2.VideoCapture(camera_index)

    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    return cap


def run_app(
    settings: Settings,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> int:
    """Run the Mtag live webcam loop. Returns process exit code."""
    cap = _open_camera(settings.camera_index, settings.frame_width, settings.frame_height)
    if not cap.isOpened():
        print(
            f"[Mtag] Error: Could not open webcam at index {settings.camera_index}. "
            "Check that a camera is connected and not used by another app, "
            "or try a different --camera index."
        )
        return 1

    tracker = FaceTracker(smoothing=settings.smoothing)
    cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)

    print(
        f"[Mtag] Running with nametag '{settings.nametag}' on camera {settings.camera_index}. "
        "Press [S] for Settings, [D] to toggle tracking box, [M] to mirror, [Q] to quit."
    )

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                print("[Mtag] Warning: Failed to read frame from webcam.")
                break

            if settings.mirror:
                frame = cv2.flip(frame, 1)

            face = tracker.update(frame)
            if face is not None:
                if settings.show_tracking_box:
                    draw_tracking_box(frame, face)
                draw_minecraft_nametag(
                    frame,
                    face,
                    nametag=settings.nametag,
                    offset_y=settings.nametag_offset_y,
                )

            draw_hud(frame, settings, tracking_active=face is not None)
            cv2.imshow(WINDOW_TITLE, frame)

            # Exit if user clicked the window's close button.
            if cv2.getWindowProperty(WINDOW_TITLE, cv2.WND_PROP_VISIBLE) < 1:
                break

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):  # Q or Esc
                break
            elif key in (ord("d"), ord("D")):
                settings.show_tracking_box = not settings.show_tracking_box
                settings.save(config_path)
            elif key in (ord("m"), ord("M")):
                settings.mirror = not settings.mirror
                settings.save(config_path)
                tracker.reset()
            elif key in (ord("s"), ord("S")):
                prev_camera = settings.camera_index
                settings = open_settings_dialog(settings, config_path=config_path)
                tracker.smoothing = settings.smoothing
                if settings.camera_index != prev_camera:
                    cap.release()
                    cap = _open_camera(
                        settings.camera_index,
                        settings.frame_width,
                        settings.frame_height,
                    )
                    tracker.reset()
                    if not cap.isOpened():
                        print(
                            f"[Mtag] Error: Could not open webcam at index {settings.camera_index}."
                        )
                        return 1
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return 0

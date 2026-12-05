"""Main webcam capture, face tracking, and nametag overlay loop."""

from __future__ import annotations

from pathlib import Path

import cv2

from mtag.camera import CameraCapture
from mtag.config import DEFAULT_CONFIG_PATH, Settings
from mtag.overlay import draw_hud, draw_minecraft_nametag, draw_tracking_box
from mtag.settings_ui import open_settings_dialog
from mtag.tracker import FaceTracker

WINDOW_TITLE = "Mtag - Webcam Face Tracking"


def run_app(
    settings: Settings,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> int:
    """Run the Mtag live webcam loop. Returns process exit code."""
    cap = CameraCapture(
        camera_index=settings.camera_index,
        camera_name=settings.camera_name,
        width=settings.frame_width,
        height=settings.frame_height,
    )
    if not cap.open():
        target = settings.camera_name or f"index {settings.camera_index}"
        print(
            f"[Mtag] Error: Could not open webcam ({target}). "
            "Make sure Abridge or your webcam is running, or try --device 'Abridge Webcam' / --camera <index>."
        )
        return 1

    tracker = FaceTracker(smoothing=settings.smoothing)
    cv2.namedWindow(WINDOW_TITLE, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_TITLE, 1120, 630)

    print(
        f"[Mtag] Running with nametag '{settings.nametag}' on {cap.active_source}. "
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
                prev_name = settings.camera_name
                settings = open_settings_dialog(settings, config_path=config_path)
                tracker.smoothing = settings.smoothing
                if settings.camera_index != prev_camera or settings.camera_name != prev_name:
                    cap.release()
                    cap = CameraCapture(
                        camera_index=settings.camera_index,
                        camera_name=settings.camera_name,
                        width=settings.frame_width,
                        height=settings.frame_height,
                    )
                    tracker.reset()
                    if not cap.open():
                        print(
                            f"[Mtag] Error: Could not open webcam ({settings.camera_name or settings.camera_index})."
                        )
                        return 1
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return 0

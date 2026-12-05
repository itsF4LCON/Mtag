"""Main Mtag application: camera capture + silent face tracking + floating Minecraft nametag."""

from __future__ import annotations

import threading
import time
from pathlib import Path

import cv2
import numpy as np

from mtag.camera import CameraCapture
from mtag.config import DEFAULT_CONFIG_PATH, Settings
from mtag.overlay import draw_minecraft_nametag
from mtag.tracker import FaceTracker
from mtag.ui import MtagDesktopWindow


def run_app(
    settings: Settings,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> int:
    """Run the standalone Mtag desktop app."""
    cap = CameraCapture(
        camera_index=settings.camera_index,
        camera_name=settings.camera_name,
        width=settings.frame_width,
        height=settings.frame_height,
    )
    if not cap.open():
        target = settings.camera_name or f"index {settings.camera_index}"
        print(
            f"[Mtag] Error: Could not open camera ({target}). "
            "Make sure Abridge or your webcam is running, or set the camera name in Settings."
        )
        return 1

    tracker = FaceTracker(smoothing=settings.smoothing)
    state_lock = threading.Lock()
    current_settings = settings
    latest_frame: np.ndarray | None = None
    connected = False
    stop_event = threading.Event()
    reopen_camera = threading.Event()

    def capture_loop() -> None:
        nonlocal cap, latest_frame, connected
        while not stop_event.is_set():
            if reopen_camera.is_set():
                reopen_camera.clear()
                with state_lock:
                    s = current_settings
                cap.release()
                cap = CameraCapture(
                    camera_index=s.camera_index,
                    camera_name=s.camera_name,
                    width=s.frame_width,
                    height=s.frame_height,
                )
                cap.open()
                tracker.reset()

            ok, frame = cap.read()
            if not ok or frame is None:
                with state_lock:
                    connected = False
                    latest_frame = None
                stop_event.wait(0.1)
                continue

            with state_lock:
                s = current_settings
            tracker.smoothing = s.smoothing

            if s.mirror:
                frame = cv2.flip(frame, 1)

            face = tracker.update(frame)
            if face is not None:
                draw_minecraft_nametag(
                    frame,
                    face,
                    nametag=s.nametag,
                    offset_y=s.nametag_offset_y,
                )

            with state_lock:
                latest_frame = frame
                connected = True

    worker = threading.Thread(target=capture_loop, name="mtag-capture", daemon=True)
    worker.start()

    def get_frame_for_ui() -> tuple[np.ndarray | None, bool]:
        with state_lock:
            return (None if latest_frame is None else latest_frame.copy()), connected

    def on_settings_changed(updated: Settings) -> None:
        nonlocal current_settings
        with state_lock:
            cam_changed = (
                updated.camera_name != current_settings.camera_name
                or updated.camera_index != current_settings.camera_index
            )
            mirror_changed = updated.mirror != current_settings.mirror
            current_settings = updated
        updated.save(config_path)
        if mirror_changed:
            tracker.reset()
        if cam_changed:
            reopen_camera.set()

    try:
        window = MtagDesktopWindow(
            settings=settings,
            get_frame=get_frame_for_ui,
            on_settings_changed=on_settings_changed,
        )
        window.run()
    finally:
        stop_event.set()
        worker.join(timeout=3.0)
        cap.release()

    return 0

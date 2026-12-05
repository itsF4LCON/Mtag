"""Unified webcam capture supporting both DirectShow named devices (via PyAV) and OpenCV indices."""

from __future__ import annotations

import platform
from typing import Iterator

import cv2
import numpy as np

try:
    import av
except ImportError:  # pragma: no cover
    av = None  # type: ignore[assignment]


class CameraCapture:
    """Reads BGR frames from either a named DirectShow device (e.g. 'Abridge Webcam') or an OpenCV index."""

    def __init__(
        self,
        camera_index: int = 0,
        camera_name: str = "",
        width: int = 1280,
        height: int = 720,
    ) -> None:
        self.camera_index = camera_index
        self.camera_name = camera_name.strip()
        self.width = width
        self.height = height

        self._cv_cap: cv2.VideoCapture | None = None
        self._av_container = None
        self._av_iter: Iterator | None = None
        self.active_source: str = ""

    @property
    def is_opened(self) -> bool:
        return self._cv_cap is not None or self._av_container is not None

    def open(self) -> bool:
        """Open the requested camera. On Windows, falls back to named DirectShow ('Abridge Webcam') via PyAV."""
        self.release()

        # 1. If a specific device name is configured (e.g., "Abridge Webcam"), try PyAV dshow first.
        if self.camera_name and self._try_open_dshow(self.camera_name):
            return True

        # 2. Try standard OpenCV capture by index.
        if self._try_open_opencv(self.camera_index):
            return True

        # 3. On Windows, if index capture failed and no explicit name was given, auto-try Abridge / OBS.
        if platform.system() == "Windows" and not self.camera_name:
            for fallback_name in ("Abridge Webcam", "Unity Video Capture", "OBS Virtual Camera"):
                if self._try_open_dshow(fallback_name):
                    return True

        return False

    def _try_open_dshow(self, device_name: str) -> bool:
        if av is None or platform.system() != "Windows":
            return False
        try:
            container = av.open(f"video={device_name}", format="dshow")
            stream = container.streams.video[0]
            stream.thread_type = "AUTO"
            self._av_container = container
            self._av_iter = container.decode(video=0)
            self.active_source = device_name
            return True
        except Exception:
            self._av_container = None
            self._av_iter = None
            return False

    def _try_open_opencv(self, index: int) -> bool:
        backends = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY] if platform.system() == "Windows" else [cv2.CAP_ANY]
        for api in backends:
            cap = cv2.VideoCapture(index, api)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                ok, _ = cap.read()
                if ok:
                    self._cv_cap = cap
                    self.active_source = f"Camera {index}"
                    return True
            cap.release()
        return False

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Read the next BGR frame."""
        if self._av_iter is not None:
            try:
                frame = next(self._av_iter)
                return True, frame.to_ndarray(format="bgr24")
            except Exception:
                return False, None

        if self._cv_cap is not None:
            ok, frame = self._cv_cap.read()
            return ok, frame if ok else None

        return False, None

    def release(self) -> None:
        if self._av_container is not None:
            try:
                self._av_container.close()
            except Exception:
                pass
            self._av_container = None
            self._av_iter = None

        if self._cv_cap is not None:
            try:
                self._cv_cap.release()
            except Exception:
                pass
            self._cv_cap = None

        self.active_source = ""

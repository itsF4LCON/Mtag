"""OpenCV YuNet (FaceDetectorYN) face tracking with EMA smoothing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parent.parent / "models" / "face_detection_yunet_2023mar.onnx"
)


@dataclass(frozen=True)
class FaceBox:
    """Axis-aligned bounding box of a tracked face in pixel coordinates."""

    x: int
    y: int
    w: int
    h: int

    @property
    def center_x(self) -> int:
        return self.x + self.w // 2

    @property
    def top_y(self) -> int:
        return self.y


class FaceTracker:
    """Detects and smoothly tracks the primary (largest) face using OpenCV YuNet."""

    def __init__(
        self,
        smoothing: float = 0.35,
        max_missed_frames: int = 10,
        score_threshold: float = 0.75,
        detect_max_width: int = 640,
        model_path: Path | str = DEFAULT_MODEL_PATH,
    ) -> None:
        self.smoothing = min(1.0, max(0.05, float(smoothing)))
        self.max_missed_frames = max(0, int(max_missed_frames))
        self.detect_max_width = max(160, int(detect_max_width))

        resolved_model = Path(model_path)
        if not resolved_model.exists():
            raise FileNotFoundError(
                f"YuNet face detection model not found at: {resolved_model}"
            )

        self._detector = cv2.FaceDetectorYN.create(
            model=str(resolved_model),
            config="",
            input_size=(320, 240),
            score_threshold=score_threshold,
            nms_threshold=0.3,
            top_k=10,
        )
        self._input_size: tuple[int, int] = (320, 240)
        self._smoothed: tuple[float, float, float, float] | None = None
        self._missed_frames = 0

    def reset(self) -> None:
        """Clear tracking state."""
        self._smoothed = None
        self._missed_frames = 0

    def update(self, frame: np.ndarray) -> FaceBox | None:
        """Detect the primary face in a BGR frame and return its smoothed FaceBox."""
        frame_h, frame_w = frame.shape[:2]
        if frame_w <= 0 or frame_h <= 0:
            return None

        # Downscale large frames for fast CPU inference, then map coordinates back.
        scale = 1.0
        if frame_w > self.detect_max_width:
            scale = self.detect_max_width / float(frame_w)
            det_w = self.detect_max_width
            det_h = max(1, int(round(frame_h * scale)))
            det_frame = cv2.resize(frame, (det_w, det_h), interpolation=cv2.INTER_LINEAR)
        else:
            det_w, det_h = frame_w, frame_h
            det_frame = frame

        if (det_w, det_h) != self._input_size:
            self._detector.setInputSize((det_w, det_h))
            self._input_size = (det_w, det_h)

        _, faces = self._detector.detect(det_frame)

        if faces is None or len(faces) == 0:
            if self._smoothed is not None and self._missed_frames < self.max_missed_frames:
                self._missed_frames += 1
                return self._to_box(self._smoothed)
            self.reset()
            return None

        # Each row is [x, y, w, h, ...landmarks..., score]. Pick the largest face.
        best = max(faces, key=lambda row: float(row[2]) * float(row[3]))
        inv_scale = 1.0 / scale
        x = float(best[0]) * inv_scale
        y = float(best[1]) * inv_scale
        w = float(best[2]) * inv_scale
        h = float(best[3]) * inv_scale

        self._missed_frames = 0

        if self._smoothed is None:
            self._smoothed = (x, y, w, h)
        else:
            alpha = self.smoothing
            sx, sy, sw, sh = self._smoothed
            self._smoothed = (
                sx + alpha * (x - sx),
                sy + alpha * (y - sy),
                sw + alpha * (w - sw),
                sh + alpha * (h - sh),
            )

        return self._to_box(self._smoothed)

    @staticmethod
    def _to_box(coords: tuple[float, float, float, float]) -> FaceBox:
        x, y, w, h = coords
        return FaceBox(int(round(x)), int(round(y)), int(round(w)), int(round(h)))

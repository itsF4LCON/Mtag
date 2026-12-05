"""Rendering helpers for the floating Minecraft-style nametag and tracking overlay."""

from __future__ import annotations

import cv2
import numpy as np

from mtag.config import Settings
from mtag.tracker import FaceBox


def draw_tracking_box(frame: np.ndarray, face: FaceBox) -> None:
    """Draw a clean face-tracking bounding box and anchor point."""
    color = (85, 255, 85)  # Minecraft-inspired bright green (BGR)
    cv2.rectangle(
        frame,
        (face.x, face.y),
        (face.x + face.w, face.y + face.h),
        color,
        2,
    )
    cv2.circle(frame, (face.center_x, face.top_y), 4, color, -1)


def draw_minecraft_nametag(
    frame: np.ndarray,
    face: FaceBox,
    nametag: str,
    offset_y: int = 35,
) -> None:
    """Render a floating Minecraft-style nametag centered above the tracked face."""
    text = nametag.strip()
    if not text:
        return

    frame_h, frame_w = frame.shape[:2]

    # Scale text subtly with face size so moving closer/farther feels natural.
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = max(0.6, min(1.4, face.w / 180.0))
    thickness = max(2, int(round(font_scale * 2)))

    (text_w, text_h), baseline = cv2.getTextSize(text, font, font_scale, thickness)

    pad_x = max(12, int(text_h * 0.45))
    pad_y = max(8, int(text_h * 0.35))
    box_w = text_w + pad_x * 2
    box_h = text_h + baseline + pad_y * 2

    # Position centered above the head, clamped inside frame bounds.
    box_x1 = int(face.center_x - box_w // 2)
    box_y2 = int(face.top_y - offset_y)
    box_y1 = box_y2 - box_h

    box_x1 = max(4, min(box_x1, frame_w - box_w - 4))
    box_y1 = max(4, min(box_y1, frame_h - box_h - 4))
    box_x2 = min(frame_w - 1, box_x1 + box_w)
    box_y2 = min(frame_h - 1, box_y1 + box_h)

    if box_x2 <= box_x1 or box_y2 <= box_y1:
        return

    # Minecraft nametag semi-transparent dark backdrop (~35% black).
    roi = frame[box_y1:box_y2, box_x1:box_x2]
    backdrop = np.zeros_like(roi)
    cv2.addWeighted(backdrop, 0.40, roi, 0.60, 0.0, dst=roi)

    text_x = box_x1 + pad_x
    text_y = box_y1 + pad_y + text_h

    # Subtle Minecraft-style drop shadow + crisp white foreground text.
    shadow_offset = max(1, int(round(font_scale * 2)))
    cv2.putText(
        frame,
        text,
        (text_x + shadow_offset, text_y + shadow_offset),
        font,
        font_scale,
        (35, 35, 35),
        thickness,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        text,
        (text_x, text_y),
        font,
        font_scale,
        (255, 255, 255),
        thickness,
        cv2.LINE_AA,
    )


def draw_hud(frame: np.ndarray, settings: Settings, tracking_active: bool) -> None:
    """Draw a minimal status/controls bar at the bottom-left of the preview window."""
    frame_h = frame.shape[0]
    status = "TRACKING" if tracking_active else "SEARCHING..."
    hint = f"[{status}]  Name: {settings.nametag}  |  [S] Settings  [D] Box  [M] Mirror  [Q] Quit"

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.5
    thickness = 1
    (w, h), baseline = cv2.getTextSize(hint, font, scale, thickness)

    x1, y2 = 10, frame_h - 10
    y1 = max(0, y2 - h - baseline - 10)
    x2 = min(frame.shape[1] - 1, x1 + w + 16)

    roi = frame[y1:y2, x1:x2]
    if roi.size > 0:
        backdrop = np.zeros_like(roi)
        cv2.addWeighted(backdrop, 0.55, roi, 0.45, 0.0, dst=roi)

    color = (120, 255, 120) if tracking_active else (100, 200, 255)
    cv2.putText(
        frame,
        hint,
        (x1 + 8, y2 - baseline - 4),
        font,
        scale,
        color,
        thickness,
        cv2.LINE_AA,
    )

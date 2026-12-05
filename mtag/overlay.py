"""Rendering helpers for the floating Minecraft-style nametag overlay."""

from __future__ import annotations

import cv2
import numpy as np

from mtag.tracker import FaceBox


def draw_tracking_box(frame: np.ndarray, face: FaceBox) -> None:
    """Optional debug bounding box (disabled by default)."""
    color = (85, 255, 85)
    cv2.rectangle(
        frame,
        (face.x, face.y),
        (face.x + face.w, face.y + face.h),
        color,
        2,
    )


def draw_minecraft_nametag(
    frame: np.ndarray,
    face: FaceBox,
    nametag: str,
    offset_y: int = 25,
) -> None:
    """Render a floating Minecraft-style nametag cleanly above the top of the user's head/hair."""
    text = nametag.strip()
    if not text:
        return

    frame_h, frame_w = frame.shape[:2]

    # Scale text smoothly with face size so moving closer/farther feels natural.
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = max(0.65, min(1.5, face.w / 170.0))
    thickness = max(2, int(round(font_scale * 2)))

    (text_w, text_h), baseline = cv2.getTextSize(text, font, font_scale, thickness)

    pad_x = max(14, int(text_h * 0.5))
    pad_y = max(8, int(text_h * 0.35))
    box_w = text_w + pad_x * 2
    box_h = text_h + baseline + pad_y * 2

    # YuNet's face box starts around the eyebrows; lift by ~48% of face height to clear hair + forehead.
    head_clearance = int(round(face.h * 0.48))
    box_x1 = int(face.center_x - box_w // 2)
    box_y2 = int(face.top_y - head_clearance - offset_y)
    box_y1 = box_y2 - box_h

    box_x1 = max(6, min(box_x1, frame_w - box_w - 6))
    box_y1 = max(6, min(box_y1, frame_h - box_h - 6))
    box_x2 = min(frame_w - 1, box_x1 + box_w)
    box_y2 = min(frame_h - 1, box_y1 + box_h)

    if box_x2 <= box_x1 or box_y2 <= box_y1:
        return

    # Minecraft nametag semi-transparent dark backdrop (~42% black).
    roi = frame[box_y1:box_y2, box_x1:box_x2]
    backdrop = np.zeros_like(roi)
    cv2.addWeighted(backdrop, 0.42, roi, 0.58, 0.0, dst=roi)

    text_x = box_x1 + pad_x
    text_y = box_y1 + pad_y + text_h

    # Crisp Minecraft-style drop shadow + white foreground text.
    shadow_offset = max(1, int(round(font_scale * 2)))
    cv2.putText(
        frame,
        text,
        (text_x + shadow_offset, text_y + shadow_offset),
        font,
        font_scale,
        (30, 30, 30),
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

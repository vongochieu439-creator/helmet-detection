from __future__ import annotations

from typing import Iterable

from .types import Detection, PpeEvent


DETECTION_COLOR = (60, 180, 75)
EVENT_COLOR = (0, 0, 255)
TEXT_COLOR = (255, 255, 255)


def draw_overlay(frame, detections: Iterable[Detection], events: Iterable[PpeEvent], fps: float):
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("Missing dependency: opencv-python. Install dependencies with: pip install -r requirements.txt") from exc

    for detection in detections:
        x1, y1, x2, y2 = [int(value) for value in detection.bbox]
        label = f"{detection.class_name} {detection.confidence:.2f}"
        cv2.rectangle(frame, (x1, y1), (x2, y2), DETECTION_COLOR, 2)
        _draw_label(cv2, frame, label, (x1, max(0, y1 - 8)), DETECTION_COLOR)

    event_list = list(events)
    for event in event_list:
        x1, y1, x2, y2 = [int(value) for value in event.bbox]
        cv2.rectangle(frame, (x1, y1), (x2, y2), EVENT_COLOR, 3)
        _draw_label(cv2, frame, _event_label(event), (x1, max(0, y1 - 28)), EVENT_COLOR)

    status = f"FPS: {fps:.1f} | Events: {len(event_list)}"
    _draw_label(cv2, frame, status, (12, 28), (40, 40, 40))
    return frame


def _draw_label(cv2, frame, text: str, origin: tuple[int, int], color: tuple[int, int, int]) -> None:
    x, y = origin
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.55
    thickness = 1
    (width, height), baseline = cv2.getTextSize(text, font, font_scale, thickness)
    top_left = (x, max(0, y - height - baseline - 4))
    bottom_right = (x + width + 8, y + baseline)
    cv2.rectangle(frame, top_left, bottom_right, color, -1)
    cv2.putText(frame, text, (x + 4, y - 4), font, font_scale, TEXT_COLOR, thickness, cv2.LINE_AA)


def _event_label(event: PpeEvent) -> str:
    labels = {
        "no_helmet": "NO HELMET",
        "person_without_helmet": "NO HELMET",
        "no_reflective_vest": "NO VEST",
        "person_without_reflective_vest": "NO VEST",
    }
    return labels.get(event.event_type, event.event_type.upper())

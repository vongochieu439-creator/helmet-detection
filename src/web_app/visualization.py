from __future__ import annotations

from typing import Iterable, Set

import cv2

from ppe_detection.types import Detection

from web_app.detection_utils import normalize_name


GREEN = (60, 180, 75)
RED = (0, 0, 255)
DARK = (35, 35, 35)
WHITE = (255, 255, 255)


def draw_result_frame(frame, detections: Iterable[Detection], no_helmet_set: Set[str]):
    for detection in detections:
        is_alert = normalize_name(detection.class_name) in no_helmet_set
        color = RED if is_alert else GREEN
        x1, y1, x2, y2 = [int(value) for value in detection.bbox]
        label = f"{detection.class_name} {detection.confidence:.2f}"
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2 if not is_alert else 3)
        _draw_label(frame, label, (x1, max(22, y1 - 8)), color)
    return frame


def _draw_label(frame, text: str, origin: tuple[int, int], color: tuple[int, int, int]) -> None:
    x, y = origin
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.6
    thickness = 1
    (width, height), baseline = cv2.getTextSize(text, font, font_scale, thickness)
    cv2.rectangle(frame, (x, y - height - baseline - 8), (x + width + 10, y + baseline), color, -1)
    cv2.putText(frame, text, (x + 5, y - 5), font, font_scale, WHITE, thickness, cv2.LINE_AA)


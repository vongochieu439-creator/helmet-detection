from __future__ import annotations

from time import perf_counter
from typing import Any, Dict, Set

import cv2
import numpy as np

from ppe_detection.detector import YoloDetector

from web_app.detection_utils import detections_to_dicts, has_no_helmet


def detect_frame(image_bytes: bytes, detector: YoloDetector, no_helmet_set: Set[str]) -> Dict[str, Any]:
    start = perf_counter()
    frame = _decode_image(image_bytes)
    detections = detector.predict(frame)
    latency_ms = round((perf_counter() - start) * 1000, 2)
    return {
        "detections": detections_to_dicts(detections),
        "has_no_helmet": has_no_helmet(detections, no_helmet_set),
        "latency_ms": latency_ms,
        "width": int(frame.shape[1]),
        "height": int(frame.shape[0]),
    }


def _decode_image(image_bytes: bytes):
    array = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("Could not decode image frame.")
    return frame


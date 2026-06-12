from __future__ import annotations

import json
from time import perf_counter
from typing import Any, Dict, Set

import cv2

from ppe_detection.detector import YoloDetector

from web_app.detection_utils import count_by_class, detections_to_dicts, has_no_helmet
from web_app.storage import Storage, now_iso
from web_app.visualization import draw_result_frame


def process_image(
    source_path,
    task_id: str,
    detector: YoloDetector,
    no_helmet_set: Set[str],
    storage: Storage,
) -> Dict[str, Any]:
    start = perf_counter()
    frame = cv2.imread(str(source_path))
    if frame is None:
        raise ValueError("Could not read uploaded image.")

    detections = detector.predict(frame)
    result_frame = draw_result_frame(frame.copy(), detections, no_helmet_set)
    result_path = storage.image_result_path(task_id)
    cv2.imwrite(str(result_path), result_frame)

    detection_payload = detections_to_dicts(detections)
    log_path = storage.log_path(task_id)
    with log_path.open("w", encoding="utf-8") as file:
        json.dump({"task_id": task_id, "task_type": "image", "detections": detection_payload}, file, ensure_ascii=False, indent=2)

    record = {
        "task_id": task_id,
        "task_type": "image",
        "created_at": now_iso(),
        "has_no_helmet": has_no_helmet(detections, no_helmet_set),
        "counts": count_by_class(detections),
        "detections": detection_payload,
        "original_path": str(source_path),
        "result_path": str(result_path),
        "result_url": storage.url_for_result(result_path),
        "log_path": str(log_path),
        "latency_ms": round((perf_counter() - start) * 1000, 2),
    }
    storage.append_record(record)
    return record


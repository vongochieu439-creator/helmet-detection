from __future__ import annotations

import json
from time import perf_counter
from typing import Any, Dict, Set

import cv2

from ppe_detection.detector import YoloDetector

from web_app.detection_utils import count_by_class, detections_to_dicts, has_no_helmet
from web_app.storage import Storage, now_iso
from web_app.visualization import draw_result_frame


def process_video(
    source_path,
    task_id: str,
    detector: YoloDetector,
    no_helmet_set: Set[str],
    storage: Storage,
) -> Dict[str, Any]:
    start = perf_counter()
    capture = cv2.VideoCapture(str(source_path))
    if not capture.isOpened():
        raise ValueError("Could not read uploaded video.")

    fps = capture.get(cv2.CAP_PROP_FPS) or 25
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if width <= 0 or height <= 0:
        capture.release()
        raise ValueError("Uploaded video has invalid dimensions.")

    result_path = storage.video_result_path(task_id)
    writer = cv2.VideoWriter(str(result_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    if not writer.isOpened():
        capture.release()
        raise ValueError("Could not create result video.")

    log_path = storage.log_path(task_id)
    processed_frames = 0
    has_violation = False
    aggregate_counts: Dict[str, int] = {}

    try:
        with log_path.open("w", encoding="utf-8") as log_file:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break

                detections = detector.predict(frame)
                frame_has_no_helmet = has_no_helmet(detections, no_helmet_set)
                has_violation = has_violation or frame_has_no_helmet

                for name, count in count_by_class(detections).items():
                    aggregate_counts[name] = aggregate_counts.get(name, 0) + count

                result_frame = draw_result_frame(frame, detections, no_helmet_set)
                writer.write(result_frame)

                if detections:
                    log_file.write(
                        json.dumps(
                            {
                                "frame_index": processed_frames,
                                "timestamp_ms": round((processed_frames / fps) * 1000, 2),
                                "has_no_helmet": frame_has_no_helmet,
                                "detections": detections_to_dicts(detections),
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
                processed_frames += 1
    finally:
        capture.release()
        writer.release()

    record = {
        "task_id": task_id,
        "task_type": "video",
        "created_at": now_iso(),
        "has_no_helmet": has_violation,
        "counts": aggregate_counts,
        "original_path": str(source_path),
        "result_path": str(result_path),
        "result_url": storage.url_for_result(result_path),
        "log_path": str(log_path),
        "total_frames": total_frames,
        "processed_frames": processed_frames,
        "fps": round(float(fps), 2),
        "latency_ms": round((perf_counter() - start) * 1000, 2),
    }
    storage.append_record(record)
    return record


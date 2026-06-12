from __future__ import annotations

import argparse
import sys
from pathlib import Path
from datetime import datetime
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ppe_detection.config import ensure_output_dirs, load_config
from ppe_detection.detector import YoloDetector
from ppe_detection.events import EventWriter
from ppe_detection.rules import PpeRuleEngine, RuleConfig
from ppe_detection.visualization import draw_overlay


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run real-time helmet detection from a camera.")
    parser.add_argument("--config", default="configs/app.yaml", help="Path to YAML config.")
    parser.add_argument("--source", default=None, help="Camera id or video/stream path. Overrides config.")
    parser.add_argument("--model", default=None, help="Path to YOLO .pt model. Overrides config.")
    parser.add_argument("--no-window", action="store_true", help="Run without showing an OpenCV window.")
    parser.add_argument("--debug", action="store_true", help="Print raw detections for troubleshooting.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config(args.config)
    ensure_output_dirs(config)

    if args.model:
        config.setdefault("model", {})["path"] = args.model

    try:
        import cv2
    except ImportError:
        print("Missing dependency: opencv-python. Run: pip install -r requirements.txt", file=sys.stderr)
        return 1

    detector = YoloDetector.from_config(config)
    rule_engine = PpeRuleEngine(RuleConfig.from_config(config))
    event_writer = EventWriter.from_config(config)

    video_config = config.get("video", {})
    source = args.source if args.source is not None else video_config.get("source", 0)
    source = _normalize_source(source)

    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        print(f"Could not open video source: {source}", file=sys.stderr)
        return 2

    width = int(video_config.get("width", 0) or 0)
    height = int(video_config.get("height", 0) or 0)
    if width:
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    if height:
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    mirror = bool(video_config.get("mirror", False))
    window_name = str(video_config.get("window_name", "头盔检测"))
    last_time = perf_counter()
    fps = 0.0

    print("Press q to quit.")
    if not args.no_window:
        print("Press s to save the current frame for troubleshooting.")
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                print("No frame received. Stopping.", file=sys.stderr)
                break

            if mirror:
                frame = cv2.flip(frame, 1)

            detections = detector.predict(frame)
            if args.debug and detections:
                print(
                    "[DETECTIONS] "
                    + ", ".join(
                        f"{item.class_name}:{item.confidence:.2f}@{tuple(round(v, 1) for v in item.bbox)}"
                        for item in detections
                    )
                )
            events = rule_engine.evaluate(detections)
            for event in events:
                payload = event_writer.write(event, frame)
                print(f"[EVENT] {payload['timestamp']} {payload['event_type']} {payload.get('image_path', '')}")

            now = perf_counter()
            delta = max(1e-6, now - last_time)
            fps = (fps * 0.85) + ((1.0 / delta) * 0.15) if fps else 1.0 / delta
            last_time = now

            frame = draw_overlay(frame, detections, events, fps)
            if not args.no_window:
                cv2.imshow(window_name, frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("s"):
                    _save_manual_frame(cv2, frame)
    finally:
        capture.release()
        if not args.no_window:
            cv2.destroyAllWindows()

    return 0


def _normalize_source(value):
    if isinstance(value, int):
        return value
    text = str(value)
    if text.isdigit():
        return int(text)
    return text


def _save_manual_frame(cv2, frame) -> None:
    captures_dir = ROOT / "data" / "captures"
    captures_dir.mkdir(parents=True, exist_ok=True)
    image_path = captures_dir / f"manual_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.jpg"
    cv2.imwrite(str(image_path), frame)
    print(f"[SAVED] {image_path}")


if __name__ == "__main__":
    raise SystemExit(main())

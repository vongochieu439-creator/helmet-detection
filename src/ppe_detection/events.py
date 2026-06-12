from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Union

from .types import PpeEvent


class EventWriter:
    def __init__(self, captures_dir: Union[str, Path], events_log: Union[str, Path], save_captures: bool = True):
        self.captures_dir = Path(captures_dir)
        self.events_log = Path(events_log)
        self.save_captures = save_captures
        self.captures_dir.mkdir(parents=True, exist_ok=True)
        self.events_log.parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "EventWriter":
        output = config.get("output", {})
        return cls(
            captures_dir=output.get("captures_dir", "data/captures"),
            events_log=output.get("events_log", "data/logs/events.jsonl"),
            save_captures=bool(output.get("save_captures", True)),
        )

    def write(self, event: PpeEvent, frame: Any) -> Dict[str, Any]:
        timestamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        payload: Dict[str, Any] = {
            "timestamp": timestamp,
            **event.to_dict(),
        }

        if self.save_captures:
            image_path = self._save_capture(event, frame)
            payload["image_path"] = str(image_path)

        with self.events_log.open("a", encoding="utf-8") as file:
            file.write(json.dumps(payload, ensure_ascii=False) + "\n")

        return payload

    def _save_capture(self, event: PpeEvent, frame: Any) -> Path:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("Missing dependency: opencv-python. Install dependencies with: pip install -r requirements.txt") from exc

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        image_path = self.captures_dir / f"{stamp}_{event.event_type}.jpg"
        cv2.imwrite(str(image_path), frame)
        return image_path

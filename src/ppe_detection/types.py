from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

BBox = Tuple[float, float, float, float]


@dataclass(frozen=True)
class Detection:
    class_id: int
    class_name: str
    confidence: float
    bbox: BBox

    def to_dict(self) -> Dict[str, object]:
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "confidence": round(float(self.confidence), 4),
            "bbox": [round(float(value), 2) for value in self.bbox],
        }


@dataclass(frozen=True)
class PpeEvent:
    event_type: str
    message: str
    confidence: float
    bbox: BBox
    source_detection: Optional[Detection] = None

    def to_dict(self) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "event_type": self.event_type,
            "message": self.message,
            "confidence": round(float(self.confidence), 4),
            "bbox": [round(float(value), 2) for value in self.bbox],
        }
        if self.source_detection:
            payload["source_detection"] = self.source_detection.to_dict()
        return payload


DetectionList = List[Detection]
EventList = List[PpeEvent]

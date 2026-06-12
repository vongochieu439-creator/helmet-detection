from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Union

from .types import Detection


class YoloDetector:
    def __init__(self, model_path: Union[str, Path], confidence: float = 0.35, iou: float = 0.45, imgsz: int = 640):
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model file not found: {self.model_path}. Put your .pt model in models/raw/ "
                "or update configs/app.yaml."
            )

        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "Missing dependency: ultralytics. Install dependencies with: pip install -r requirements.txt"
            ) from exc

        self.model = YOLO(str(self.model_path))
        self.confidence = confidence
        self.iou = iou
        self.imgsz = imgsz

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "YoloDetector":
        model_config = config.get("model", {})
        return cls(
            model_path=model_config.get("path", "models/raw/helmet.pt"),
            confidence=float(model_config.get("confidence", 0.35)),
            iou=float(model_config.get("iou", 0.45)),
            imgsz=int(model_config.get("imgsz", 640)),
        )

    def predict(self, frame: Any) -> List[Detection]:
        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            iou=self.iou,
            imgsz=self.imgsz,
            verbose=False,
        )
        if not results:
            return []

        result = results[0]
        names = getattr(result, "names", {}) or getattr(self.model, "names", {})
        detections: List[Detection] = []

        boxes = getattr(result, "boxes", None)
        if boxes is None:
            return detections

        for box in boxes:
            xyxy = box.xyxy[0].tolist()
            confidence = float(box.conf[0])
            class_id = int(box.cls[0])
            class_name = str(names.get(class_id, class_id)).strip()
            detections.append(
                Detection(
                    class_id=class_id,
                    class_name=class_name,
                    confidence=confidence,
                    bbox=(float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])),
                )
            )

        return detections

from __future__ import annotations

from dataclasses import dataclass, field
from time import monotonic
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

from .types import BBox, Detection, PpeEvent


@dataclass
class RuleConfig:
    min_confidence: float = 0.35
    cooldown_seconds: float = 5.0
    enable_person_checks: bool = True
    require_helmet: bool = True
    require_vest: bool = True
    person_classes: Set[str] = field(default_factory=lambda: {"person"})
    helmet_classes: Set[str] = field(default_factory=lambda: {"helmet", "hardhat", "safety_helmet"})
    no_helmet_classes: Set[str] = field(default_factory=lambda: {"no_helmet", "no-hardhat", "no hardhat"})
    vest_classes: Set[str] = field(default_factory=lambda: {"reflective_vest", "safety_vest", "vest"})
    no_vest_classes: Set[str] = field(default_factory=lambda: {"no_reflective_vest", "no_vest", "no-vest", "no vest"})

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "RuleConfig":
        raw = config.get("rules", {})
        return cls(
            min_confidence=float(raw.get("min_confidence", 0.35)),
            cooldown_seconds=float(raw.get("cooldown_seconds", 5)),
            enable_person_checks=bool(raw.get("enable_person_checks", True)),
            require_helmet=bool(raw.get("require_helmet", True)),
            require_vest=bool(raw.get("require_vest", True)),
            person_classes=_name_set(raw.get("person_classes", ["person"])),
            helmet_classes=_name_set(raw.get("helmet_classes", ["helmet", "hardhat", "safety_helmet"])),
            no_helmet_classes=_name_set(raw.get("no_helmet_classes", ["no_helmet", "no-hardhat", "no hardhat"])),
            vest_classes=_name_set(raw.get("vest_classes", ["reflective_vest", "safety_vest", "vest"])),
            no_vest_classes=_name_set(raw.get("no_vest_classes", ["no_reflective_vest", "no_vest", "no-vest", "no vest"])),
        )


class PpeRuleEngine:
    def __init__(self, rule_config: RuleConfig):
        self.config = rule_config
        self._last_event_at: Dict[str, float] = {}

    def evaluate(self, detections: Sequence[Detection], now: Optional[float] = None) -> List[PpeEvent]:
        timestamp = monotonic() if now is None else now
        confident = [item for item in detections if item.confidence >= self.config.min_confidence]
        events: List[PpeEvent] = []

        events.extend(self._direct_violation_events(confident))

        if self.config.enable_person_checks:
            events.extend(self._person_based_events(confident))

        return [event for event in events if self._allowed_by_cooldown(event, timestamp)]

    def _direct_violation_events(self, detections: Sequence[Detection]) -> List[PpeEvent]:
        events: List[PpeEvent] = []
        for detection in detections:
            name = _normalize_name(detection.class_name)
            if name in self.config.no_helmet_classes:
                events.append(
                    PpeEvent(
                        event_type="no_helmet",
                        message="未佩戴安全帽",
                        confidence=detection.confidence,
                        bbox=detection.bbox,
                        source_detection=detection,
                    )
                )
            elif name in self.config.no_vest_classes:
                events.append(
                    PpeEvent(
                        event_type="no_reflective_vest",
                        message="未穿反光衣",
                        confidence=detection.confidence,
                        bbox=detection.bbox,
                        source_detection=detection,
                    )
                )
        return events

    def _person_based_events(self, detections: Sequence[Detection]) -> List[PpeEvent]:
        persons = [item for item in detections if _normalize_name(item.class_name) in self.config.person_classes]
        helmets = [item for item in detections if _normalize_name(item.class_name) in self.config.helmet_classes]
        vests = [item for item in detections if _normalize_name(item.class_name) in self.config.vest_classes]

        events: List[PpeEvent] = []
        for person in persons:
            if self.config.require_helmet and not _has_related_object(person.bbox, helmets, region="head"):
                events.append(
                    PpeEvent(
                        event_type="person_without_helmet",
                        message="人员未匹配到安全帽",
                        confidence=person.confidence,
                        bbox=person.bbox,
                        source_detection=person,
                    )
                )
            if self.config.require_vest and not _has_related_object(person.bbox, vests, region="body"):
                events.append(
                    PpeEvent(
                        event_type="person_without_reflective_vest",
                        message="人员未匹配到反光衣",
                        confidence=person.confidence,
                        bbox=person.bbox,
                        source_detection=person,
                    )
                )
        return events

    def _allowed_by_cooldown(self, event: PpeEvent, now: float) -> bool:
        key = event.event_type
        last_at = self._last_event_at.get(key)
        if last_at is not None and now - last_at < self.config.cooldown_seconds:
            return False
        self._last_event_at[key] = now
        return True


def _has_related_object(person_bbox: BBox, objects: Iterable[Detection], region: str) -> bool:
    target = _person_region(person_bbox, region)
    for item in objects:
        center_x, center_y = _center(item.bbox)
        if _point_inside((center_x, center_y), target) or _intersection_ratio(item.bbox, target) >= 0.15:
            return True
    return False


def _person_region(bbox: BBox, region: str) -> BBox:
    x1, y1, x2, y2 = bbox
    height = y2 - y1
    if region == "head":
        return (x1, y1, x2, y1 + height * 0.45)
    return (x1, y1 + height * 0.2, x2, y2)


def _center(bbox: BBox) -> tuple[float, float]:
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def _point_inside(point: tuple[float, float], bbox: BBox) -> bool:
    x, y = point
    x1, y1, x2, y2 = bbox
    return x1 <= x <= x2 and y1 <= y <= y2


def _intersection_ratio(source: BBox, target: BBox) -> float:
    sx1, sy1, sx2, sy2 = source
    tx1, ty1, tx2, ty2 = target
    ix1 = max(sx1, tx1)
    iy1 = max(sy1, ty1)
    ix2 = min(sx2, tx2)
    iy2 = min(sy2, ty2)
    intersection = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    source_area = max(1.0, (sx2 - sx1) * (sy2 - sy1))
    return intersection / source_area


def _name_set(values: Iterable[str]) -> Set[str]:
    return {_normalize_name(value) for value in values}


def _normalize_name(value: object) -> str:
    return str(value).strip().lower().replace(" ", "_")

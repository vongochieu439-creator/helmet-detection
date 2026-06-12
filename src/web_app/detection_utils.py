from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Set

from ppe_detection.types import Detection


def normalize_name(value: object) -> str:
    return str(value).strip().lower().replace(" ", "_")


def configured_names(values: Iterable[str]) -> Set[str]:
    return {normalize_name(value) for value in values}


def no_helmet_names(config: Dict[str, Any]) -> Set[str]:
    rules = config.get("rules", {})
    return configured_names(rules.get("no_helmet_classes", ["no_helmet"]))


def has_no_helmet(detections: Sequence[Detection], names: Set[str]) -> bool:
    return any(normalize_name(item.class_name) in names for item in detections)


def count_by_class(detections: Sequence[Detection]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for item in detections:
        key = item.class_name
        counts[key] = counts.get(key, 0) + 1
    return counts


def detections_to_dicts(detections: Sequence[Detection]) -> List[Dict[str, object]]:
    return [item.to_dict() for item in detections]


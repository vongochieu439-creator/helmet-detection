from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ppe_detection.rules import PpeRuleEngine, RuleConfig
from ppe_detection.types import Detection


class PpeRuleEngineTests(unittest.TestCase):
    def test_direct_no_helmet_event(self):
        engine = PpeRuleEngine(RuleConfig(cooldown_seconds=0))
        events = engine.evaluate(
            [
                Detection(class_id=1, class_name="no_helmet", confidence=0.9, bbox=(10, 10, 80, 120)),
            ],
            now=1.0,
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, "no_helmet")

    def test_person_with_helmet_and_vest_has_no_event(self):
        engine = PpeRuleEngine(RuleConfig(cooldown_seconds=0))
        events = engine.evaluate(
            [
                Detection(class_id=0, class_name="person", confidence=0.95, bbox=(0, 0, 100, 220)),
                Detection(class_id=1, class_name="helmet", confidence=0.9, bbox=(30, 5, 70, 45)),
                Detection(class_id=2, class_name="reflective_vest", confidence=0.88, bbox=(20, 70, 85, 170)),
            ],
            now=1.0,
        )
        self.assertEqual(events, [])

    def test_person_without_vest_creates_event(self):
        engine = PpeRuleEngine(RuleConfig(cooldown_seconds=0))
        events = engine.evaluate(
            [
                Detection(class_id=0, class_name="person", confidence=0.95, bbox=(0, 0, 100, 220)),
                Detection(class_id=1, class_name="helmet", confidence=0.9, bbox=(30, 5, 70, 45)),
            ],
            now=1.0,
        )
        self.assertEqual([event.event_type for event in events], ["person_without_reflective_vest"])

    def test_cooldown_suppresses_repeated_event(self):
        engine = PpeRuleEngine(RuleConfig(cooldown_seconds=5))
        detections = [Detection(class_id=1, class_name="no_helmet", confidence=0.9, bbox=(10, 10, 80, 120))]

        first = engine.evaluate(detections, now=1.0)
        second = engine.evaluate(detections, now=3.0)

        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])


if __name__ == "__main__":
    unittest.main()

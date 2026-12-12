from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.data_loader import load_game_data
from src.economy import (
    analyze_crit_build,
    compute_economy_summary,
    evaluate_rebirth_plan,
    recommend_purchases,
)
from src.images import count_droid_images, get_droid_image_path, get_images_dir
from src.models import UserState, format_credits, format_duration
from src.state_manager import StateManager


class DroidTycoonCoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.project_data_dir = Path(__file__).resolve().parent.parent / "data"
        self.data, _ = load_game_data(self.project_data_dir)

    def test_load_game_data_integrity(self) -> None:
        self.assertEqual(len(self.data.droids), 114)
        self.assertEqual(sum(1 for d in self.data.droids if d.is_fusion), 28)
        self.assertGreaterEqual(len(self.data.material_tiers), 5)
        self.assertGreaterEqual(len(self.data.rebirths), 9)
        self.assertIsNotNone(self.data.droid_by_name("MOUSE"))
        self.assertIsNotNone(self.data.droid_by_name("X-ONK"))
        self.assertIsNotNone(self.data.droid_by_name("B2EMO"))
        self.assertIsNotNone(self.data.droid_by_name("B1 MERCENARY"))

    def test_economy_and_rebirth_higher_tier_rule(self) -> None:
        state = UserState(
            unlocked_tiers={
                "cb": "gold",         # Oro cumple requisito Base
                "pit": "base",
                "drk_1_probe": "base",
            },
            active_droids={
                "cb": True,
                "pit": True,
                "drk_1_probe": True,
            },
            current_credits=10000,
            target_rebirth=1,
            global_multiplier=2.0,
            slot_bonus_enabled=True,
        )
        summary = compute_economy_summary(self.data, state)
        self.assertEqual(summary.unlocked_count, 3)
        self.assertGreater(summary.income_per_sec, 0)

        plan = evaluate_rebirth_plan(self.data, state, summary.income_per_sec, rebirth_level=1)
        self.assertIsNotNone(plan)
        assert plan is not None
        self.assertTrue(plan.all_droids_ready)
        self.assertTrue(plan.ready_to_rebirth)

    def test_recommendations_prioritize_missing_rebirth_droids(self) -> None:
        state = UserState(target_rebirth=1)
        recs = recommend_purchases(self.data, state, limit=10)
        self.assertTrue(any(r.needed_for_target_rebirth for r in recs))

    def test_crit_analysis(self) -> None:
        analysis = analyze_crit_build(
            crit_chance_pct=25.0,
            crit_damage_mult=2.0,
            multistrike_pct=10.0,
            base_damage=100.0,
            chopper_bonus=True,
        )
        self.assertEqual(analysis.effective_crit_chance_pct, 50.0)
        self.assertGreater(analysis.avg_damage_per_hit, 100.0)

    def test_state_persistence_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "user_state.json"
            manager = StateManager(state_path=path)
            original = UserState(
                unlocked_tiers={"mouse": "diamond"},
                checklist_done={"p1_depots": True},
                always_on_top=True,
                opacity=0.85,
            )
            manager.save(original)
            loaded = manager.load()
            self.assertEqual(loaded.unlocked_tiers, {"mouse": "diamond"})
            self.assertTrue(loaded.checklist_done["p1_depots"])
            self.assertTrue(loaded.always_on_top)
            self.assertAlmostEqual(loaded.opacity, 0.85)

    def test_formatters(self) -> None:
        self.assertEqual(format_credits(1500), "1.5 K")
        self.assertEqual(format_credits(2500000), "2.5 M")
        self.assertEqual(format_duration(95), "1 m 35 s")

    def test_every_droid_has_portrait(self) -> None:
        self.assertIsNotNone(get_images_dir(), "No se encontró la carpeta data/images")
        missing = [d.id for d in self.data.droids if get_droid_image_path(d.id) is None]
        self.assertEqual(missing, [], f"Droids sin retrato: {missing}")
        self.assertEqual(count_droid_images(), len(self.data.droids))


if __name__ == "__main__":
    unittest.main()

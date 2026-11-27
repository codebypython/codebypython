"""Unit tests for the @codebypython Mature Pixel RPG Overview generator & metrics tools."""

from __future__ import annotations

import datetime as dt
import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import fetch_github_metrics as fetcher  # noqa: E402
import generate_pixel_rpg as generator  # noqa: E402
import validate_pixel_overview as validator  # noqa: E402


class TestPixelRpgOverview(unittest.TestCase):
    def test_streak_and_calendar_math(self) -> None:
        as_of = dt.date(2026, 11, 28)
        window_start = dt.date(2026, 11, 20)
        daily = {
            "2026-11-20": 2,
            "2026-11-21": 1,
            "2026-11-22": 0,
            "2026-11-23": 3,
            "2026-11-24": 4,
            "2026-11-25": 2,
            "2026-11-26": 1,
            "2026-11-27": 5,
            "2026-11-28": 3,
        }
        stats = fetcher.compute_streaks_and_activity(daily, window_start, as_of)
        self.assertEqual(stats["active_days"], 8)
        self.assertEqual(stats["current_streak"], 6)
        self.assertEqual(stats["longest_streak"], 6)
        self.assertEqual(stats["window_days"], 9)

        cal = fetcher.build_53_week_calendar(daily, as_of)
        self.assertEqual(len(cal["calendar"]), 53 * 7)
        self.assertEqual(cal["total_last_53_weeks"], 21)

    def test_deterministic_svg_generation_palette_and_xml_validity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = pathlib.Path(tmp_dir)
            metrics_path = tmp_path / "metrics.json"
            assets_a = tmp_path / "assets_a"
            assets_b = tmp_path / "assets_b"

            fetcher.main(
                [
                    "--demo-preview",
                    "--as-of",
                    "2026-11-28",
                    "--output",
                    str(metrics_path),
                ]
            )
            written_a = generator.generate_all_assets(metrics_path, assets_a)
            written_b = generator.generate_all_assets(metrics_path, assets_b)
            self.assertEqual(len(written_a), 6)
            self.assertEqual(len(written_b), 6)

            for p_a, p_b in zip(written_a, written_b):
                text_a = p_a.read_text(encoding="utf-8")
                text_b = p_b.read_text(encoding="utf-8")
                self.assertEqual(text_a, text_b)
                self.assertEqual(validator.find_emojis_in_text(text_a), [])
                for neon_hex in validator.PROHIBITED_NEON_HEXES:
                    self.assertNotIn(neon_hex, text_a.upper())
                tree = ET.parse(p_a)
                self.assertTrue(tree.getroot().tag.endswith("svg"))

            svg_errors = validator.validate_svgs(assets_a)
            self.assertEqual(svg_errors, [])

    def test_lifelong_skill_levels_are_realistic_and_monotonic(self) -> None:
        undergrad_metrics = generator.normalize_metrics(
            {
                "updated_at": "2026-11-28",
                "commits": {"year_2025": 341, "year_2026": 1020, "total_2025_2026": 1361},
                "activity": {"active_days": 352},
                "languages": [
                    {"name": "Python", "percent": 45.0},
                    {"name": "JavaScript", "percent": 28.0},
                    {"name": "TypeScript", "percent": 16.0},
                    {"name": "C# / PowerShell", "percent": 11.0},
                ],
            }
        )
        undergrad_skills = generator.compute_lifelong_skills(undergrad_metrics)
        self.assertEqual(len(undergrad_skills), 4)
        for _, lit_pips, lv, _, _, _ in undergrad_skills:
            # Year 3-4 student should sit realistically in LV.10..LV.25/100, never inflated 90+
            self.assertGreaterEqual(lv, 8)
            self.assertLessEqual(lv, 28)
            self.assertGreaterEqual(lit_pips, 1)
            self.assertLessEqual(lit_pips, 4)

        veteran_metrics = generator.normalize_metrics(
            {
                "updated_at": "2063-11-28",
                "commits": {"year_2025": 5000, "year_2026": 45000, "total_2025_2026": 50000},
                "activity": {"active_days": 10000},
                "languages": [
                    {"name": "Python", "percent": 50.0},
                    {"name": "JavaScript", "percent": 20.0},
                    {"name": "TypeScript", "percent": 20.0},
                    {"name": "C# / PowerShell", "percent": 10.0},
                ],
            }
        )
        veteran_skills = generator.compute_lifelong_skills(veteran_metrics)
        for u_item, v_item in zip(undergrad_skills, veteran_skills):
            self.assertGreater(v_item[2], u_item[2])
            self.assertLess(v_item[2], 99)


if __name__ == "__main__":
    unittest.main()

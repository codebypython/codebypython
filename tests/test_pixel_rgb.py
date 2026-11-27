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


if __name__ == "__main__":
    unittest.main()

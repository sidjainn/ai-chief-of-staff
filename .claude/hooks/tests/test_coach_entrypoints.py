"""Check shared coach entry points without running either workflow."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]


class CoachEntrypoints(unittest.TestCase):
    def test_discovery_and_separation(self):
        for name, other in (("weekly-coach", "garmin"), ("garmin-monthly-coach", "weekly-coach")):
            canonical = ROOT / ".agents/skills" / name / "SKILL.md"
            alias = ROOT / ".claude/skills" / name / "SKILL.md"
            self.assertTrue(alias.samefile(canonical))
            skill = canonical.read_text(encoding="utf-8")
            self.assertIn(f"name: {name}\n", skill)
            self.assertNotIn(other, skill.lower())

    def test_monthly_review_contract(self):
        folder = ROOT / ".agents/skills/garmin-monthly-coach"
        skill = (folder / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("$garmin-monthly-coach", (folder / "agents/openai.yaml").read_text())
        for path in ("analysis/coach_reviews.jsonl", "reports/coach_report_YYYY-MM-DD.md",
                     "LATEST.md", "CHANGELOG.md"):
            self.assertIn("garmin/" + path, skill)
        self.assertNotIn("weeks/", skill)

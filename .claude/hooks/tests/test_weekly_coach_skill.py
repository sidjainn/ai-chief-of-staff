"""Offline compatibility checks for the shared weekly-coach instructions."""

from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

HOOKS = Path(__file__).resolve().parents[1]
ROOT = HOOKS.parents[1]
sys.path.insert(0, str(HOOKS))
try:
    import posthog_weekly_coach_capture as hook
finally:
    sys.path.pop(0)

SKILL = (ROOT / ".agents/skills/weekly-coach/SKILL.md").read_text(encoding="utf-8")
REFLECTION, SUMMARY = re.findall(r"```markdown\n(.*?)\n```", SKILL, re.S)


class WeeklyCoachContract(unittest.TestCase):
    def test_record_sections(self):
        self.assertIn("# Reflection — Week <ISO> (covering <prior ISO>)", REFLECTION)
        self.assertEqual(re.findall(r"^## (.+)$", REFLECTION, re.M), [
            "Status on big items from the previous week",
            "State this week",
            "Wins (last week)",
            "Running (Garmin)",
            "Items you have been stuck on",
            "Patterns (6w cadence / 12w episodic)",
            "Charter coverage scorecard",
            "Next week — major items (load = state)",
            "What I'd push the user on this week",
        ])

    def test_legacy_links(self):
        for old, anchor, heading in [
            ("Carry-forward (prior coaching → execution)",
             "carry-forward-prior-coaching--execution",
             "Status on big items from the previous week"),
            ("Stuck-on (interference + next action)",
             "stuck-on-interference--next-action",
             "Items you have been stuck on"),
        ]:
            self.assertIn(old, SKILL)
            self.assertIn(f'<a name="{anchor}"></a>\n\n## {heading}\n', REFLECTION)
        self.assertIn('<a name="what-id-push-the-user-on-this-week"></a>', SKILL)

    def test_shared_sources(self):
        for ref in (".claude/scripts/coach-sources.md",
                    ".claude/skills/garmin-monthly-coach/SKILL.md"):
            self.assertIn(ref, SKILL)
            self.assertTrue((ROOT / ref).is_file())
        for key in ("WEEKLY_COACH_REFLECTIONS_ROOT_ID", "review_week", "plan_week",
                    "sheet.cadence", "sheet.episodic", "review_start"):
            self.assertIn(key, SKILL)

    def _parse_template(self, **overrides):
        # Exercise only the file parser, never the hook entry point or transport.
        fields = re.findall(r"^- (\w+): ", SUMMARY, re.M)
        self.assertCountEqual(fields, hook.CORE_KEYS)
        self.assertEqual(SUMMARY.splitlines()[0], "## Week <ISO> — coaching")
        values = {
            "next_week_items": "2",
            "rolled_over_items": "3",
            "pillars_served": "4/6",
            "pillars_at_risk": "[A, B]",
            "pillars_episodic_due": "[B (last block: 2029-08-01)]",
            "state": "steady",
            "intervention_hit_rate": "1/3",
            "interference_top": "friction",
            "chronic_in_immunity_map": "1",
            "top_question": '"What changed?"',
            "intent": "Try one change.",
        }
        values.update(overrides)
        block = SUMMARY.replace("<ISO>", "2030-W01")
        for key, value in values.items():
            block = re.sub(rf"^- {key}: .+$", f"- {key}: {value}", block, flags=re.M)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.md"
            path.write_text(block, encoding="utf-8")
            return hook._parse_coach_log(path)

    def test_template_round_trip(self):
        result = self._parse_template()
        self.assertEqual(result["iso_week"], "2030-W01")
        self.assertEqual(result["next_week_items"], 2)
        self.assertEqual(result["rolled_over_items"], 3)
        self.assertEqual((result["pillars_served"], result["pillars_total"]), (4, 6))
        self.assertEqual(result["pillars_at_risk"], ["A", "B"])
        self.assertEqual(result["pillars_episodic_due"], ["B (last block: 2029-08-01)"])
        self.assertEqual(result["state"], "steady")
        self.assertEqual((result["intervention_acted"], result["intervention_total"]), (1, 3))
        self.assertEqual(result["interference_top"], "friction")
        self.assertEqual(result["chronic_in_immunity_map"], 1)
        self.assertEqual(result["top_question"], "What changed?")
        self.assertEqual(result["intent"], "Try one change.")
        self.assertEqual(result["narrative"], [])

    def test_no_commitments_or_substantive_question(self):
        result = self._parse_template(
            next_week_items="0", intervention_hit_rate="0/0", intent='""',
            top_question='""', interference_top='""', pillars_at_risk="[]",
            pillars_episodic_due="[]",
        )
        self.assertEqual(result["next_week_items"], 0)
        self.assertEqual((result["intervention_acted"], result["intervention_total"]), (0, 0))
        for field in ("top_question", "intent", "interference_top"):
            self.assertEqual(result[field], "")
        for field in ("pillars_at_risk", "pillars_episodic_due", "narrative"):
            self.assertEqual(result[field], [])

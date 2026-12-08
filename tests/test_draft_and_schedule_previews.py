import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def script(relative):
    target = ROOT / relative
    spec = importlib.util.spec_from_file_location(target.stem, target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


intake = script("skills/thankyou/scripts/draft_intake.py")
schedule = script("skills/routines/scripts/make_routines.py")


class PreviewTests(unittest.TestCase):
    def test_ambiguous_milestone_stops_with_one_question(self):
        result = intake.assess({
            "recipient": {"state": "confirmed", "required": True},
            "milestone": {"state": "ambiguous", "required": True},
            "contribution": {"state": "missing", "required": True},
        })
        self.assertEqual(result["status"], "needs_clarification")
        self.assertEqual(result["field"], "milestone")
        self.assertEqual(result["question"].count("?"), 1)
        self.assertNotIn("draft", result)
        self.assertEqual(intake.assess({})["field"], "recipient")
        self.assertEqual(intake.assess({"recipient": {"state": "confirmed", "required": True},
                                        "milestone": {"state": "missing", "required": False}})["status"],
                         "ready_to_draft")
        # Every supported draft skill links the manual form of the gate, even without scripts.
        for prefix in (ROOT, ROOT / "directory/personalaiskills"):
            for skill in ("thankyou", "reconnect", "kudos"):
                self.assertIn("missing-facts.md", (prefix / "skills" / skill / "SKILL.md").read_text())
            self.assertTrue((prefix / "skills/thankyou/references/missing-facts.md").exists())
            self.assertTrue((prefix / "skills/thankyou/references/channel-preview.md").exists())

    def test_sms_preserves_long_unicode_and_email_preview_names_attachments(self):
        body = "Muchas gracias, Lucía 🌿. " * 50
        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp, "note.json")
            note.write_text(json.dumps({"body": [body.strip()], "greeting": "Hola, Lucía",
                                        "attachments": ["recuerdo.png"], "subject": "Gracias, Lucía",
                                        "quote": {"text": "No room for this quote in SMS"}}), encoding="utf-8")
            result = {}
            for channel in ("sms", "email"):
                result[channel] = json.loads(subprocess.check_output([
                    sys.executable, str(ROOT / "skills/thankyou/scripts/share.py"), str(note),
                    "--channel", channel, "--preview", "--json", "--to", "+15550000000",
                ], text=True))
                self.assertIn(body.strip(), result[channel]["text"])
                self.assertNotIn("link", result[channel])
            self.assertNotIn("No room", result["sms"]["text"])
            self.assertIsNone(result["sms"]["subject"])
            self.assertGreater(result["sms"]["utf16_units"], 700)
            self.assertEqual(result["email"]["subject"], "Gracias, Lucía")
            self.assertIn("recuerdo.png", result["email"]["attachment_names"])

    def test_dst_gap_and_fold_are_one_occurrence_per_local_date(self):
        cfg = {"me": {"name": "Synthetic"}, "timezone": "America/Los_Angeles",
               "routines": {"daily-brief": {"time": "02:10", "days": "daily"}}}
        spring = schedule.preview_occurrences(cfg, date(2026, 3, 7), 3)
        self.assertEqual(len(spring), 3)
        self.assertEqual(spring[1]["local_time"], "2026-03-08T03:00:00-07:00")
        cfg["routines"]["daily-brief"]["time"] = "01:10"
        fall = schedule.preview_occurrences(cfg, date(2026, 10, 31), 3)
        self.assertEqual(len({row["occurrence_key"] for row in fall}), 3)
        self.assertEqual(fall[1]["local_time"], "2026-11-01T01:10:00-07:00")
        self.assertEqual(fall[2]["local_time"], "2026-11-02T01:10:00-08:00")

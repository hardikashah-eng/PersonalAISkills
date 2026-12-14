import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/thankyou/scripts/review_draft.py"
PACKET = {"audience": "direct:person-1", "channel": "email", "text": "Thanks",
          "commitments": ["Send the notes Monday", "Bring tea"], "attachment_ids": ["notes@v1"],
          "source_notes": ["PRIVATE fixture source"]}


class DraftReviewTests(unittest.TestCase):
    def compare(self, prior, proposed, *, check=True):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ("reviewed.json", "new.json")]
            for path, value in zip(paths, (prior, proposed)):
                path.write_text(json.dumps(value), encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), *map(str, paths)],
                                  check=check, capture_output=True, text=True)

    def test_scope_is_bound_to_audience_and_attachment_version(self):
        for update in ({"audience": "group:team"}, {"attachment_ids": ["notes@v2"]},
                       {"channel": "sms"}, {"text": "Thanks!"}):
            result = json.loads(self.compare(PACKET, {**PACKET, **update}).stdout)
            self.assertEqual(result["status"], "fresh_review_required")
            self.assertEqual(result["changed_fields"], list(update))
            self.assertTrue(result["preview_only"])
        result = json.loads(self.compare(PACKET, PACKET).stdout)
        self.assertEqual(result["status"], "matches_reviewed_snapshot")
        self.assertTrue(result["preview_only"])

    def test_diff_excludes_source_and_unchanged_commitments(self):
        run = self.compare(PACKET, {**PACKET, "commitments": ["Send the notes Tuesday", "Bring tea"]})
        self.assertNotIn("PRIVATE fixture source", run.stdout)
        self.assertNotIn("Bring tea", run.stdout)
        self.assertEqual(json.loads(run.stdout)["commitment_diff"],
                         [{"before": ["Send the notes Monday"], "after": ["Send the notes Tuesday"]}])
        run = self.compare(PACKET, {"source_notes": ["PRIVATE fixture source"]}, check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertNotIn("PRIVATE fixture source", run.stderr)

    def test_directory_setup_still_works_without_optional_script(self):
        edition = ROOT / "directory/personalaiskills"
        self.assertFalse((edition / SCRIPT.relative_to(ROOT)).exists())
        manual = (edition / "skills/thankyou/references/draft-review.md").read_text(encoding="utf-8")
        self.assertIn("Markdown-only", manual)
        self.assertIn("Compare the same five fields on paper", manual)
        self.assertIn("ask for fresh review", manual)

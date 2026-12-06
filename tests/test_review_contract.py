import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "skills/routines/scripts/review_preflight.py"
DIRECTORY = ROOT / "directory/personalaiskills"
FIXTURES = Path(__file__).with_name("review_fixtures.json")
SPEC = importlib.util.spec_from_file_location("review_preflight", RUN)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class ReviewTests(unittest.TestCase):
    def test_both_edition_contracts_against_synthetic_cases(self):
        fixtures = json.loads(FIXTURES.read_text())
        for edition in (ROOT, DIRECTORY):
            contract = json.loads((edition / "skills/routines/references/review-contract.json").read_text())
            for f in fixtures["cases"]:
                with self.subTest(edition=edition.name, case=f["name"]):
                    o = mod.preflight(f["packet"], fixtures["as_of"], contract)
                    self.assertEqual(o["status"], f["expected"])
                    self.assertFalse(o["may_send"])
                    if "reason" in f:
                        self.assertIn(f["reason"], o["reasons"])
            for skill in ("thankyou", "kudos", "intro", "comfort"):
                self.assertIn("../routines/references/current-consent.md",
                              (edition / "skills" / skill / "SKILL.md").read_text())
            self.assertNotIn("scripts/review_preflight.py",
                             (DIRECTORY / "skills/routines/references/current-consent.md").read_text())

    def test_ordinary_private_dm_needs_individual_owner_approval_not_recipient_opt_in(self):
        as_of = "2026-12-06T12:00:00+00:00"
        for edition in (ROOT, DIRECTORY):
            contract = json.loads((edition / "skills/routines/references/review-contract.json").read_text())
            for skill in ("thankyou", "kudos"):
                with self.subTest(edition=edition.name, skill=skill):
                    packet = dict(skill=skill, scheduled=True, recipients=["person-a"], channel="dm-a",
                                  revision="rev-a", delivery="ordinary_private_dm")
                    out = mod.preflight(packet, as_of, contract)
                    self.assertEqual(out["status"], "ready_for_owner_review")
                    self.assertTrue(out["requires_individual_owner_approval"])
                    self.assertFalse(out["may_send"])
                    for change in (dict(consent={"status": "withdrawn"}), dict(delivery="public"),
                                   dict(recipients=["person-a", "person-b"])):
                        self.assertEqual(mod.preflight({**packet, **change}, as_of, contract)["status"], "review")

    def test_cli_receipts_fail_closed_and_do_not_copy_private_values(self):
        data = {
            "audience": "team",
            "claims": [
                {"text": "Added a retry regression", "evidence_ids": ["receipt-a"]},
                {"text": "Saved 200 hours", "evidence_ids": ["receipt-a"]},
                {"text": "Private incident details", "evidence_ids": ["receipt-b", "receipt-c"]},
                {"text": "Added a retry regression", "evidence_ids": ["receipt-a", "unknown"]},
            ],
            "evidence": [
                {"id": "receipt-a", "verified_claim": "Added a retry regression",
                 "share_text": "Added a retry regression", "approved_audiences": ["team"]},
                {"id": "receipt-b", "verified_claim": "Private incident details", "source": "sensitive URI"},
                {"id": "receipt-c", "verified_claim": "Unrelated evidence",
                 "share_text": "Private incident details", "approved_audiences": ["team"]},
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "packet.json"
            p.write_text(json.dumps(data))
            proc = subprocess.run([sys.executable, str(RUN), "receipts", str(p)],
                                  check=True, text=True, capture_output=True)
        out = json.loads(proc.stdout)
        self.assertEqual(out["share_claims"], ["Added a retry regression"])
        self.assertEqual([r["status"] for r in out["private_receipts"]],
                         ["approved_phrase", "unsupported_or_unverified", "private_review_only",
                          "unsupported_or_unverified"])
        for marker in ("Private incident details", "sensitive URI", "Saved 200 hours"):
            self.assertNotIn(marker, proc.stdout)

    def test_generated_schedules_recheck_consent_in_both_editions(self):
        proc = subprocess.run([sys.executable, str(ROOT / "skills/routines/scripts/make_routines.py"),
                               str(ROOT / "skills/routines/examples/team-lead/routines.json"), "--json"],
                              check=True, text=True, capture_output=True)
        full = json.loads(proc.stdout)
        committed = json.loads((ROOT / "skills/routines/examples/team-lead/routines-plan.json").read_text())
        self.assertEqual(full, committed, "regenerate the full edition's committed routines plan")
        directory = json.loads((DIRECTORY / "skills/routines/examples/team-lead/routines-plan.json").read_text())
        for out in (full, directory):
            self.assertTrue(out)
            for case in out:
                self.assertIn("Recheck current consent", case["prompt"])
                self.assertIn("never in send all", case["prompt"])
                self.assertIn("Do not contact recipients", case["prompt"])

#!/usr/bin/env python3
"""Validate synthetic/current consent metadata and draft evidence locally; never send."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def instant(value):
    if not isinstance(value, str):
        return None
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.utcoffset() is not None else None


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def recipients(value):
    if not isinstance(value, list) or not value or not all(nonempty(x) for x in value):
        return ()
    return tuple(sorted(value)) if len(set(value)) == len(value) else ()


def preflight(data, as_of, contract=None):
    """A consent snapshot is checked by a person/source at run time, not self-asserted by the drafter."""
    now = instant(as_of)
    if now is None:
        raise ValueError("as_of must include a timezone offset")
    if contract is None:
        contract = json.loads((Path(__file__).parent.parent / "references/review-contract.json").read_text())
    if contract["version"] != 1 or contract["can_send"] is not False:
        raise ValueError("unsupported review contract")
    skill = data.get("skill")
    override = contract["skill_overrides"].get(skill, {})
    target = recipients(data.get("recipients"))
    revision, channel = data.get("revision"), data.get("channel")
    failure = []
    if not target or not nonempty(revision) or not nonempty(channel):
        failure.append("missing_or_ambiguous_destination_or_revision")
    if type(data.get("scheduled")) is not bool:
        failure.append("scheduled_status_unknown")
    if "required_recipients" in override and len(target) != override["required_recipients"]:
        failure.append("intro_needs_two_people")
    if override.get("scheduled") is False and data.get("scheduled") is not False:
        failure.append("comfort_never_scheduled")
    # The trusted caller determines whether this is an ordinary one-to-one
    # DM after verifying the provider destination and checking for restrictions.
    owner_approval_pending = (
        override.get("ordinary_private_dm_uses_owner_approval") is True
        and data.get("delivery") == "ordinary_private_dm"
        and len(target) == 1
        and "consent" not in data
    )
    if not failure and owner_approval_pending:
        return {"status": "ready_for_owner_review", "reasons": [], "may_send": False,
                "requires_individual_owner_approval": True}
    proof = data.get("consent")
    if not isinstance(proof, dict):
        proof = {}
    checked = instant(proof.get("checked_at"))
    expires = instant(proof.get("expires_at"))
    if proof.get("status") != "verified" or checked is None or checked > now or now - checked > timedelta(hours=contract["max_consent_age_hours"]):
        failure.append("consent_missing_stale_or_withdrawn")
    if ("expires_at" in proof and (expires is None or expires <= now)):
        failure.append("consent_expired")
    if target != recipients(proof.get("recipients")) or revision != proof.get("revision") or channel != proof.get("channel"):
        failure.append("consent_does_not_match_exact_item")
    if override.get("all_recipients_opt_in") and (len(target) != 2 or recipients(proof.get("opted_in")) != target):
        failure.append("double_opt_in_missing")
    if failure:
        return {"status": "review", "reasons": failure, "may_send": False}
    # A verified consent check never turns a routine into an automatic sender.
    return {"status": "ready_for_owner_review", "reasons": [], "may_send": False}


def receipts(data):
    """The private report references evidence; the share projection includes only approved phrases."""
    lookup = {}
    for source in data.get("evidence", []):
        key = source.get("id")
        if not nonempty(key) or key in lookup:
            raise ValueError("evidence IDs must be unique nonempty strings")
        lookup[key] = source
    audience = data.get("audience")
    if not nonempty(audience):
        raise ValueError("audience is required")
    private, share = [], []
    for i, claim in enumerate(data.get("claims", []), 1):
        text = claim.get("text")
        refs = claim.get("evidence_ids")
        if not isinstance(refs, list) or not all(nonempty(x) for x in refs):
            refs = []
        linked = [lookup.get(key) for key in refs]
        if (not nonempty(text) or not linked or any(s is None for s in linked)
                or not any(text == s.get("verified_claim") for s in linked)):
            verdict = "unsupported_or_unverified"
        elif not any(text == s.get("verified_claim") == s.get("share_text")
                     and isinstance(s.get("approved_audiences"), list)
                     and audience in s["approved_audiences"] for s in linked):
            verdict = "private_review_only"
        else:
            verdict = "approved_phrase"
            share.append(text)
        private.append({"claim_number": i, "status": verdict, "source_ids": refs})
    return {"private_receipts": private, "share_claims": share, "requires_owner_review": True}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("operation", choices=["preflight", "receipts"])
    ap.add_argument("input", type=Path)
    ap.add_argument("--as-of", help="ISO timestamp with offset; defaults to current UTC")
    args = ap.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        as_of = args.as_of or datetime.now(timezone.utc).isoformat()
        result = preflight(data, as_of) if args.operation == "preflight" else receipts(data)
    except (ValueError, OSError, AttributeError, TypeError):
        ap.error("invalid review packet; check array/object shapes, unique evidence IDs, and timestamps")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

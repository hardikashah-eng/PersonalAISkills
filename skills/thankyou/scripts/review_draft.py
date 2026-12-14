"""Compare a proposed copy-only draft with a previously reviewed snapshot."""
import argparse
import json
from difflib import SequenceMatcher
from pathlib import Path

FIELDS = ("audience", "channel", "text", "commitments", "attachment_ids")


def _packet(value):
    if not isinstance(value, dict):
        raise ValueError("Expected a draft review packet")
    clean = {}
    for field in FIELDS:
        item = value.get(field)
        if field in {"commitments", "attachment_ids"}:
            if not isinstance(item, list) or any(not isinstance(v, str) or not v.strip() for v in item):
                raise ValueError(f"Supply {field} as a list of nonempty strings (or [])")
        elif not isinstance(item, str) or not item.strip():
            raise ValueError(f"Supply a nonempty {field}")
        clean[field] = item
    return clean


def compare(reviewed, proposed):
    """This is just a comparison, never verification of permission or an approval."""
    prior, current = _packet(reviewed), _packet(proposed)
    changed = [field for field in FIELDS if prior[field] != current[field]]
    old, new = prior["commitments"], current["commitments"]
    edits = [
        {"before": old[i:j], "after": new[k:l]}
        for op, i, j, k, l in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes()
        if op != "equal"
    ]
    return {
        "status": "fresh_review_required" if changed else "matches_reviewed_snapshot",
        "changed_fields": changed,
        "commitment_diff": edits,
        "preview_only": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviewed", type=Path)
    parser.add_argument("proposed", type=Path)
    args = parser.parse_args()
    try:
        reviewed = json.loads(args.reviewed.read_text(encoding="utf-8"))
        proposed = json.loads(args.proposed.read_text(encoding="utf-8"))
        print(json.dumps(compare(reviewed, proposed), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        # Never echo untrusted input or a filename to a review surface.
        parser.exit(2, f"Cannot compare review packets ({type(exc).__name__}). Use the offline checklist.\n")


if __name__ == "__main__":
    main()

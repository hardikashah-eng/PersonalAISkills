#!/usr/bin/env python3
"""Check draft prerequisites locally, using only fact states rather than message text."""
import argparse
import json
from pathlib import Path

QUESTIONS = {
    "recipient": "Which person is this note for?",
    "relationship": "How do you know the person this is for?",
    "milestone": "Which milestone or shared moment should this note recognize?",
    "contribution": "What specifically did this person do that you want to recognize?",
}


def assess(facts: dict) -> dict:
    if not isinstance(facts, dict) or set(facts) - QUESTIONS.keys():
        raise ValueError("intake must contain only recognized fact keys")
    for name, item in facts.items():
        if (not isinstance(item, dict) or item.keys() != {"state", "required"}
                or item["state"] not in ("confirmed", "missing", "ambiguous")
                or type(item["required"]) is not bool):
            raise ValueError(f"invalid fact state for {name}")
    for name, question in QUESTIONS.items():
        item = facts.get(name, {})
        # Omitting a recipient record must not accidentally permit a draft.
        if (name == "recipient" or item.get("required")) and item.get("state") != "confirmed":
            return {"status": "needs_clarification", "field": name, "question": question}
    return {"status": "ready_to_draft"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("facts", type=Path)
    args = parser.parse_args()
    try:
        result = assess(json.loads(args.facts.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

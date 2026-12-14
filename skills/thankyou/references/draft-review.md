# Offline draft review and consent scope

Before reusing a reviewed draft, compare five fields from its review snapshot:
the exact intended audience (verified destination, not display name), delivery
channel, full copy including subject if applicable, explicit commitments
(actions, owners and dates), and attachment identities (version or digest, not
filename alone). A change to any field requires fresh review from the owner for
the new version. Owner approval and any recipient consent required for this
audience and content are separate checks. A comparison is never permission to
send or share. If either packet is incomplete, treat scope as unknown and
request fresh review.

Show changed field names and only the old and new recipient-facing commitment
wording when that list changed. Do not include source notes, transcripts, raw
evidence, or unrelated private context in the comparison. To decide, use the
existing copy-only preview of the exact proposed draft. Commitments must be
provided explicitly; this workflow does not infer them from free text.

## Offline setup self-check

1. Open this checklist and the copy-only channel preview on this device. No
   connector credentials or network access are needed.
2. In the full edition, if Python and
   `skills/thankyou/scripts/review_draft.py` are available, run
   `python3 skills/thankyou/scripts/review_draft.py reviewed.json proposed.json`.
   Use JSON objects with `audience`, `channel`, `text` strings and
   `commitments` and `attachment_ids` string lists (empty when absent).
3. If the script or Python is absent, as expected in the directory edition,
   compare the same five fields on paper or in a local text document. Mark
   changes or missing fields, show only the recipient-facing commitment changes,
   and return to the copy-only channel preview. Do not install anything or turn
   on connectors for this check.

Try it offline: change an approved one-to-one note's audience to a team channel.
Mark both audience and channel changed, and ask for fresh review instead of
carrying over permission. A private source note used to write it should never
appear in the comparison.

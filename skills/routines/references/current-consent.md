# Current consent preflight

Use the same [review contract](review-contract.json) in both editions. A scheduled routine can prepare
a private owner review only. No consent state automatically sends anything.

1. Identify the exact recipients by unambiguous identifiers, the destination
   or channel, and the revision of the full draft and attachments. A material
   edit invalidates the old revision. An exact recipient set is required;
   an extra or ambiguous recipient goes to review.
2. Recheck the current consent record with its authorized source during the
   run, not the wording of the old draft. Missing, unknown, withdrawn,
   expired or more than 24 hours since verification goes to review. Do not
   contact recipients to perform this check; seek private owner review
   instead. Check again immediately before any later authorized send.
3. **ThankYou:** show the one exact message, recipient, channel and attachments
   for approval; a past approval never covers changed content or recipients.
4. **Intro:** private opt-in asks are separate. Don't draft or send the actual
   introduction before both named people agree to it. A changed pairing or
   one missing opt-in returns to review with no contact details in any shared copy.
5. **Comfort:** starts only on an explicit request, never on a schedule.
6. Label unresolved items **Needs review**, with what is missing, not
   send-ready and not eligible for “send all.” Even a fully verified item
   requires the owner's current exact approval at delivery.

Full edition: `python3 skills/routines/scripts/review_preflight.py preflight packet.json`.
Directory edition: apply the numbered checks directly, without running scripts.

A packet uses `skill`, `scheduled`, `recipients` (opaque IDs), `channel`
(exact destination ID), `revision` (opaque immutable draft version), and
`consent`: `status` (`verified`, `withdrawn`, or `unknown`), the same three
binding fields, offset-aware `checked_at`, optional `expires_at`, and
`opted_in` (both recipient IDs for Intro). A caller verifies consent from its
source; the helper checks packet consistency, not the identity or authority
of the person who supplied it. Don't copy the packet into a recipient draft.

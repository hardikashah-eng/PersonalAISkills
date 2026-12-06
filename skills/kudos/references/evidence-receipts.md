# Evidence receipts for Kudos and Spotlight

For each proposed impact statement, show a private receipt with the claim
number, the source reference you checked, and whether it genuinely supports
the exact statement. A source link alone does not prove a claim. A PR that
changed a retry policy, for example, does not prove how many incidents it
prevented. Remove unsupported quantities or turn them into questions for
the owner. Keep draft statistics distinct from measured outcomes.

The owner preview and outgoing draft are separate. Keep source IDs, internal
links, quotes, reviewers, and private details in the owner preview only.
Use an outgoing phrase only if it matches independently verified evidence
and the phrase is cleared for the exact destination. Verification alone
does not imply permission to share. Approval of the exact draft still applies.

Full edition: the local `review_preflight.py receipts` helper can check a
packet of `audience`, `claims` (`text`, `evidence_ids`) and `evidence`
(`id`, `verified_claim`, optional exact `share_text` and
`approved_audiences`). The helper does not infer semantic support or grant
permissions; verify claims and sharing permissions first. Only
`share_claims` can enter the outgoing draft; don't copy the whole report.
The directory edition applies the same checks directly without running scripts.

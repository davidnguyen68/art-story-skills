# Approval and recovery

Log each decision with artifact path/version, reviewer and evidence (session statement or source record); timestamp only when known. Acceptance applies to the specific artifact and any count/mapping approved with it. Preserve earlier versions and never overwrite an accepted master.

Invalidation dependencies:
- Changed story/reference/canvas: master and affected downstream outputs need review.
- Changed master: object plan, exports, Stage 0, PSD and handoff require rechecking and affected approvals.
- Changed count/ownership/selection: plan, affected assets/background, PSD and handoff.
- Changed object pixels: object approval, relevant Stage 0 removal, PSD and previews.
- Changed background: Stage 0 approval, PSD and previews.
- Artist PSD correction: reconcile external assets/placements/inventory, then final review.

Revalidate unaffected work instead of regenerating it unnecessarily. Record why something remains valid. A packaging-only change that preserves accepted content does not require artistic reapproval. Pause dependent work at the unresolved gate; do not ask for permissions already given. Human reviews are actual production decisions, not automatic approval from a filename.

Track AI processing, human review, manual correction, revision rounds and waiting separately; use unknown when unobserved. After a failed attempt diagnose before retrying. Repeated similar failures should produce a concrete blocker or alternate method, not endless regeneration.

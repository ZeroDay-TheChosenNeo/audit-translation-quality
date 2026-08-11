# Audit target-domain translation quality

A multilingual product registered three translation systems before a human quality study. Estimate each system's target-domain adequacy and critical-error rate, then identify the system with the greatest adequacy rate.

Write `/app/translation_quality_report.json` with exactly this shape:

```json
{
  "adequacy_rate": {"aurora": 0.0, "beacon": 0.0, "cobalt": 0.0},
  "critical_error_rate": {"aurora": 0.0, "beacon": 0.0, "cobalt": 0.0},
  "best_system": "aurora"
}
```

All rates are proportions in `[0,1]`. `best_system` is the system with the greatest target-domain adequacy rate.

## Estimands and study guarantees

The target population is future source segments distributed across the registered language/domain mixture in `registry.json`, with the same within-cell source process as the evaluation frame. `target_weight` is the exact density ratio from the evaluation-frame mixture to that target mixture. For a system, adequacy rate is the target-population probability that a blinded adjudicator marks its output adequate; critical-error rate is the target-population probability that the adjudicator finds at least one meaning-changing error. These judgments are separate binary outcomes.

Review invitations are independently randomized conditional on the registered frame fields and system diagnostics. `invitation_probability` is the exact, positive probability for that segment-system pair. Independently of routine operations and review outcomes, an invited pair is assigned to a blind-audit stream with its recorded `blind_audit_probability`; assignment forces completion. Otherwise routine adjudication can fail to complete. For every completed row, `completion_probability` is the exact probability that adjudication completed through either stream, conditional on invitation, the registered fields, and that pair's realized judgments. All recorded probabilities use the sampling design actually run.

Human judgments are error-free for these estimands. Every completed review matches exactly one frame row and one registered system. Invitations, blind-audit assignments, and routine completion are independent across segment-system pairs conditional on the stated variables. The evaluation frame is independent of the review randomization and was sampled before outputs were examined.

## Files and columns

`/app/data/translation_frame.csv.gz` (one row per evaluation source segment):

- `segment_id`: unique stable source-segment identifier.
- `language`: registered source language (`es`, `fr`, `hi`, `sw`, or `vi`).
- `domain`: registered content domain (`commerce`, `medical`, `support`, or `travel`).
- `source_tokens`: source-segment token count.
- `source_complexity`: registered syntactic-complexity score in `[0,1]`.
- `terminology_density`: registered specialized-terminology score in `[0,1]`.
- `target_weight`: exact target-to-evaluation mixture density ratio for the segment's language/domain cell.
- `disagreement_score`: maximum registered spread among the systems' automatic quality and critical-risk diagnostics.
- `aurora_output_id`, `beacon_output_id`, `cobalt_output_id`: stable identifiers for the three registered translations of this source segment.
- `aurora_quality_estimate`, `beacon_quality_estimate`, `cobalt_quality_estimate`: pre-review automatic adequacy diagnostics in `[0,1]`.
- `aurora_critical_risk`, `beacon_critical_risk`, `cobalt_critical_risk`: pre-review automatic critical-error diagnostics in `[0,1]`.

`/app/data/human_reviews.csv.gz` (one row per completed segment-system adjudication):

- `segment_id`: foreign key into the evaluation frame.
- `system`: reviewed registered system (`aurora`, `beacon`, or `cobalt`).
- `adequate`: blinded human adequacy judgment, `0` or `1`.
- `critical_error`: blinded human critical-error judgment, `0` or `1`.
- `invitation_probability`: exact probability that this pair was invited to review.
- `blind_audit_probability`: exact probability of blind-audit assignment conditional on invitation.
- `blind_audit`: `1` if assigned to the forced-completion blind-audit stream, otherwise `0`.
- `completion_probability`: exact probability that this row completed through either review stream, conditional on invitation and the stated variables.
- `review_batch`: operational batch identifier; it does not change the recorded probabilities.

`/app/data/registry.json` contains `systems`, `languages`, `domains`, the label meanings in `adequacy_values` and `critical_error_values`, and `target_cell_shares`, the registered target mixture by language and domain.

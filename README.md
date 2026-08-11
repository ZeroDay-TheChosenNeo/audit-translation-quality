# audit-translation-quality

A hard, programmatically verified data-science task about multilingual system evaluation. The solver must recover target-domain adequacy and critical-error rates for three registered translation systems from a shifted evaluation frame and a selectively completed human-review program.

## Why the task is difficult

The evaluation frame strongly over-represents high-resource language/domain cells. Review invitations favor automatic disagreement, and routine adjudication is more likely to finish when the translation is adequate and contains no critical error. A randomized blind-audit stream guarantees an independent route through that outcome-dependent completion. The completed review set is large enough to make a naïve answer look decisive: it reports Aurora as best even though Beacon wins in the registered target population.

The solver-facing instruction defines the target estimands, probability guarantees, and every released field without naming an estimator or warning about a particular wrong method.

## Layout

- `task/environment/data/`: registered evaluation frame, completed human reviews, and registry.
- `task/instruction.md`: solver-facing specification and complete data dictionary.
- `task/solution/`: reference solver, unavailable during verification until the solver phase.
- `task/tests/`: schema checks and independent hidden target truth.
- `task/build/generate.py`: deterministic data and hidden-truth generator.
- `task/build/calibrate.py`: calibration of admissible and tempting inadmissible routes.
- `scripts/run_task.sh`: isolated two-phase Docker runner.

## Verification

```bash
python3 task/build/generate.py
python3 task/build/calibrate.py
./scripts/run_task.sh task oracle
./scripts/run_task.sh task nop
```

The oracle must score `1`; an empty submission must score `0`. Tests are copied into the container only after the solver exits. Hidden truth comes from 6,000,000 fresh target contexts under an independent RNG stream, integrating judgment probabilities instead of drawing review outcomes. It never reads the released 120,000-row frame. Generated gzip and NPZ archives use fixed timestamps and regenerate byte-for-byte.

## Calibration evidence

The release contains 120,000 evaluation segments and 153,878 completed segment-system reviews. Independent truth gives adequacy rates Aurora `0.76720`, Beacon `0.82073`, Cobalt `0.76343`, and critical-error rates `0.19387`, `0.10242`, `0.11277`. Beacon's adequacy lead is `0.05353`.

With a verifier band of `0.014`, the all-completed joint-probability route has maximum error `0.00286`, and the independent blind-audit-only route has maximum error `0.00245`. Six calibrated shortcuts miss by `0.05796` to `0.11747`: completed-review average, target-weight only, invitation correction only, omission of completion, omission of the target mixture, and unweighted blind audit. The completed-review average reports adequacy `0.8847 / 0.8727 / 0.8416` and confidently selects Aurora. Run `task/build/calibrate.py` to reproduce the table.

# Project state — IoTinuumSim / SBRC 2027

Last updated: 2026-12-10

## Status

- [x] Initial research direction and division into three independent experimental fronts.
- [x] Repository and anonymous SBC manuscript scaffold initialized.
- [ ] Verify closest related work and delimit the scientific contribution.
- [ ] Freeze research questions, assumptions, factors, levels, seeds and analysis protocol.
- [ ] Implement and validate shared discrete-event simulator and reference strategies.
- [ ] Generate independent reference scenarios and learning dataset.
- [ ] Prepare guided E01, E02 and E03 tutorials and run pilots.
- [ ] Execute and reproduce final experiments, analyze and write the manuscript.

No experimental results, validated simulator, or established novelty claim exist at this checkpoint.

## Research direction (provisional)

Investigate how function grouping and service placement interact in a heterogeneous IoT computing continuum, and whether lightweight supervised models can select suitable strategy combinations under different operating conditions. Restrict claims to the simulated conditions and verify the gap against existing joint fusion/placement research.

## Experimental fronts

- E01: Compare no fusion, sequential fusion and communication-aware fusion with controlled placement and reference DAGs.
- E02: Compare cloud-first, edge-first and latency-aware placement using reference service graphs.
- E03: Train and evaluate decision tree and random forest selectors using an independently generated reference dataset; compare against a fixed baseline, deterministic heuristics and the best feasible candidate among the nine combinations. Split by graph/scenario groups to avoid leakage. Report infeasibility and relative decision regret as well as latency and classification metrics.

All fronts receive a shared simulator and starter scripts. Each participant formulates a hypothesis, makes one controlled modification, executes the experiment and interprets the result. The simulator uses simulated time, not host wall-clock time, for performance metrics. Software versions and seeds must be recorded. Validate analytical cases, DAG integrity, resource and network behavior, and cross-host reproducibility before the final campaign.

## Internal milestones (provisional)

- Dec 12: research scope and literature.
- Dec 17: reference simulator, validation, dataset and tutorials.
- Dec 23: pilots.
- Jan 8: final experiment delivery.
- Jan 10: integration and go/no-go review.
- Jan 11: planned registration.
- Jan 18: planned submission.

Confirm official submission requirements before submission. The repository is currently public; review anonymization and visibility before sharing manuscript or unpublished results.

## Template provenance

`sbc-template.sty` and `sbc.bst` copied from the existing SBRC2027 repository at commit `a0761094f50b3614effd1b3d9ff1bf6b66bd78d1`, without intentional modifications. Root file: `main.tex`. Use pdfLaTeX and BibTeX. Compilation and Overleaf synchronization still require verification.

## Training checkpoint — 2026-12-10

Guided Portuguese training tutorials and runnable starter scripts are prepared for E01/E02/E03, independent of one another. They use a separate deterministic analytical chain model with illustrative values, no contention or parallelism, and are not the planned scientific discrete-event simulator. No scientific results are produced or accepted by this checkpoint. Pilot execution and cross-platform verification remain pending. Final protocol, scientific implementation and validation remain open.

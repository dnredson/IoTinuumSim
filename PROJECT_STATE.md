# Project state — IoTinuumSim / WGRS 2027

Last updated: 2026-12-10

## Status

- [x] Initial research direction and division into three independent experimental fronts.
- [x] Repository and anonymous SBC manuscript scaffold initialized.
- [ ] Verify closest related work and delimit the scientific contribution.
- [ ] Freeze research questions, assumptions, factors, levels, seeds and analysis protocol.
- [x] Implement exploratory v2 DES and reference strategies.
- [x] Run v2 local acceptance checks (Windows; all five campaigns replayed, deterministic CSVs identical).
- [ ] Independently review and calibrate scientific model.
- [x] Implement disjoint reference scenario generation and grouped learning evaluation.
- [ ] Execute and inspect v2 dataset; freeze independent confirmatory groups.
- [x] Prepare guided E01, E02 and E03 training tutorials.
- [x] Verify v1 training scripts locally (Windows; six repeatable campaigns).
- [x] Verify v2 locally.
- [ ] Complete student pilots.
- [ ] Execute and reproduce final experiments, analyze and write the manuscript.

No experimental results, validated simulator, or established novelty claim exist at this checkpoint.

## Research direction (provisional)

Investigate how function grouping and service placement interact in a heterogeneous IoT computing continuum, and whether lightweight supervised models can select suitable strategy combinations under different operating conditions. Restrict claims to the simulated conditions and verify the gap against existing joint fusion/placement research.

## Experimental fronts

- E01: Compare no fusion, sequential fusion and communication-aware fusion with controlled placement and reference DAGs.
- E02: Compare cloud-first, edge-first and latency-aware placement using reference service graphs.
- E03: Train and evaluate decision tree and random forest selectors using an independently generated reference dataset; compare against a fixed baseline, deterministic heuristics and the best feasible candidate among the nine combinations. Split by graph/scenario groups to avoid leakage. Report infeasibility and relative decision regret as well as latency and classification metrics.

All fronts receive a shared simulator and starter scripts. Each participant formulates a hypothesis, makes one controlled modification, executes the experiment and interprets the result. The simulator uses simulated time, not host wall-clock time, for performance metrics. Software versions and seeds must be recorded. Validate analytical cases, DAG integrity, resource and network behavior, and cross-host reproducibility before the final campaign.

## Internal milestones (provisional; WGRS call not yet confirmed)

- December 2026: verify training scripts locally; distribute tutorials; discuss hypotheses and pilot outputs. No mandatory work during the holiday break.
- January 2027: literature review, freeze research questions and protocol, implement and validate the scientific simulator.
- February 2027: execute final campaigns, evaluate sensitivity and learning generalization, reproduce and consolidate results.
- March 2027: draft, review and submit if compatible with the official WGRS call. Set actual internal deadlines after the call is published.

The former Jan 11 registration / Jan 18 submission milestones concerned the SBRC main track and are superseded for this project.

Confirm official submission requirements before submission. The repository is currently public; review anonymization and visibility before sharing manuscript or unpublished results.

## Template provenance

`sbc-template.sty` and `sbc.bst` copied from the existing SBRC2027 repository at commit `a0761094f50b3614effd1b3d9ff1bf6b66bd78d1`, without intentional modifications. Root file: `main.tex`. Use pdfLaTeX and BibTeX. Compilation and Overleaf synchronization still require verification.

## Training checkpoint — 2026-12-10

Guided Portuguese training tutorials and runnable starter scripts are prepared for E01/E02/E03, independent of one another. They use a separate deterministic analytical chain model with illustrative values, no contention or parallelism, and are not the planned scientific discrete-event simulator. No scientific results are produced or accepted by this checkpoint. Pilot execution and cross-platform verification remain pending. Final protocol, scientific implementation and validation remain open.

## Venue decision — 2026-12-10

The intended submission is WGRS 2027, not the SBRC main track. Provisional manuscript title: Learning-Assisted Service Management in the IoT Computing Continuum: Exploring Function Grouping and Placement Trade-offs.

The contribution is an exploratory, reproducible characterization of service-management trade-offs, including whether lightweight learning improves decisions over competitive deterministic alternatives. Existing joint fusion and placement literature must be acknowledged. No claim that machine learning is necessary or better is made in advance. The scientific protocol must compare a context-sensitive deterministic baseline, fixed strategy selected using training data, and exhaustive evaluation of the candidate set; measure decision quality and decision cost separately; validate simulated parameters and assess sensitivity. Training data are not scientific evidence. Any later main-track extension must cite the workshop paper and contribute substantial new scientific results (e.g. new algorithms, dynamic binding, and physical validation); do not submit duplicate contributions.

Repository visibility and anonymous-review requirements must be checked against the WGRS call. The supervisor's local acceptance runner is deliberately not part of the repository or student deliverables. Local acceptance testing does not replace validation of the scientific simulator.

## Exploratory v2 checkpoint — 2026-12-10

The v1 local acceptance report passed its functional and repeatability checks. Its exploratory accuracy/regret discrepancy motivates, but does not confirm, the revised research question. Keep v1 artifacts and actual preliminary results private. The v2 pilot adds a deterministic Python discrete-event engine (not SimPy), DAGs, finite request batches, shared FIFO resources, controlled grouping and placement contrasts, grouped bootstrap intervals, separate development and test graph groups, cost regression, a contextual deterministic baseline, and shifted-infrastructure evaluation. See study/PROTOCOL.md. The title is revised to focus on decision quality beyond accuracy. The v2 code is published but local acceptance and independent scientific review are pending. The illustrative parameters are not calibrated; no final results or novelty claims are made. A fresh group range and frozen protocol are mandatory before confirmatory use. The private acceptance runner is not committed. Deadline metrics are deferred until application-specific deadlines are justified.

## V3 Gate A — certified decision quality (exploratory)

The supervisor approved investigating budget-aware certified joint grouping and placement, retaining management focus and WGRS as initial target. Main-track submission is conditional on evidence and scope; no duplicate submission. See `certified/README.md` for proof, assumptions, prior art and pilot commands. The prototype is additive; v2 code, manuscript and tutorials remain intact pending Gate A. ML ranking is deliberately deferred. The certificate covers only the finite explicit pool and deterministic simulator; floating-point implementation is not formally verified. Gate A execution, raw v2 outlier audit, literature full-text review, parameter grounding and independent confirmation remain pending. Preserve unpublished results privately.

## V3 Gate B — scaling and exact numeric certificates

Gate A local exploratory results reported by supervisor: no observed bound/certificate violations; archive and independent review pending. Preserve Gate A unchanged. Gate B is additive: integer-time DES, exact rational bounds, larger nested deduplicated candidate pools, matched paired wall-clock benchmark and offline bound ablation. See certified/GATE_B.md. Local acceptance and evaluation are pending; no performance claims yet. Student contributions may be modest and independent; see certified/STUDENT_TASKS.md. The manuscript remains at v2 until the new scope is supported by data and independent review. Core development and rigor checks are coordination responsibilities. No change to venue decision.

## V3 Gate B.1 — 2026-12-11

Gate B local exploratory execution was reported successful. The next engineering gate preserves the exact model and ordered candidate pool, adds per-call generation caches, integer-scaled equivalent bounds, eager LB4 and progressive lazy refinement. Five-way end-to-end paired benchmark includes optimized exhaustive as a fair control. See certified/GATE_B1.md. Implementation published; local differential validation and timing pending. Adaptive method selection and learned ranking are deferred until these results are analyzed. No manuscript or student tutorial changes; no final claims. The same Gate B graphs are intentionally reused for engineering comparison, not confirmation.

## V3 Gate C — 2026-12-11

Gate B.1 was locally executed and analyzed as an exploratory engineering checkpoint. Its progressive deterministic search is now the reference for learned ranking. Gate C is additive: matched eager rankings, progressive analytic and residual seeding, distinct train/validation/test graph groups, exact certificate audits, count-budget and instrumented elapsed-time trace evaluation. See certified/GATE_C.md. Model performance is not assumed; retain the deterministic method if learned ranking does not add value. Local Gate C validation and execution remain pending. No manuscript or earlier implementation changes. The next phase after Gate C analysis is validation and protocol freeze rather than open-ended feature additions.

## V3 Gate D.0 — external workload provenance

Gate C completed locally; learning benefits mixed, progressive deterministic baseline retained pending external confirmation. User requested recognized external workload sources; preserve synthetic controlled pilots. Added pinned WfInstances manifest, strict audit/import adapter, deterministic external benchmark, and verified KIOS acquisition (format review pending). See certified/GATE_D0.md. No synthetic parameter calibration or external execution results claimed. No manuscript or prior algorithm changes. External learning transfer, family-held-out evaluation and KIOS mapping require audit before proceeding.

## V3 Gate D.1 — KIOS latency adaptation

Gate D.0 quick local pilot reported successful; 27/42 eligible WfInstances from two families. KIOS archive inspected and pinned by SHA-256. Added six-device model using source task latencies and capability sets from original article Tables III/IV/VI, exact resource bounds, capability-aware grouping, independent Fraction audit and matched benchmark. See certified/GATE_D1.md. This is an explicit latency-focused adaptation, not replication of the original multiobjective constraints. Local execution pending. Preserve prior algorithms and manuscript. Full external and ML evaluation follow pilot review.

## WGRS scope and Gate E — 2026-12-11

User selected WGRS. Central research question is when joint grouping and placement improve latency enough to justify decision cost. External D0/D1 campaigns completed locally (exploratory). Gate E adds E1 matched grouping/placement ablation and E2 KIOS budget-aware learned seeding with graph-disjoint development split. See certified/GATE_E.md. Local execution pending; no new scientific claims or manuscript/slides changes. Prior algorithms and datasets retained. Student contributions are small but substantive analyses/reproduction tasks. Limit further experiments to gaps needed to answer the central RQ, preserve negative results.

## Gate E.3 — final WGRS algorithm pilot

E1/E2 completed locally and were reviewed: joint optimization often but not invariably improves modeled latency; learned candidate seeding did not consistently outperform deterministic search. E3 compares fixed policies, a simple rule, a shallow decision tree and small random forest for pre-search strategy selection, with graph-disjoint development splits, exact pool-level certificates and end-to-end timings including inference. See certified/GATE_E3.md. The local run is pending. WGRS scope frozen against further algorithm additions after E3 regardless of ML outcome. No manuscript or slide changes. Remaining work: analysis, literature/proof review, student tasks and manuscript.

## WGRS consolidation — 2026-12-12

E3 completed locally and reviewed; learned strategies did not consistently outperform always-joint. Algorithm development closed for WGRS. Reopened result archives and recomputed external and E1 candidate minima, paired speedups, E1 trade-off accounting, E2 budget summaries and E3 selected-pool outcomes. Added certified/WGRS_RESULTS.md (provenance and numerical evidence), WGRS_RELATED_WORK.md (targeted source-grounded comparison and limitations), WGRS_SCOPE.md (RQ, three experiments, proof sketch and freeze). No new algorithms, experiments, raw data publication, manuscript or slides. Independent proof review, complete novelty verification and WGRS policy check remain pending. Next: individual tutorials and manuscript/meeting materials.

## WGRS student tutorials

Added independent Portuguese tutorials and read-only analysis scripts for matched grouping (E1), joint decision trade-off (E1), and learned assistance (E2/E3), with controlled subset reproduction and provenance. See students/README.md. Existing frozen scientific implementations and manuscript unchanged; raw inputs shared privately. Local execution of the new student wrappers remains to be verified. Student contribution is interpretation and reproduction, not nominal attribution.

## WGRS teaching-first revision

Replaced student tasks with guided lessons: concepts, solved examples, archived-result interpretation, short written discussion, optional subset reproduction. Added DAG/assignment visualization from pinned KIOS source and recorded E1 candidates, plus E3 label distribution and decision tree reconstruction from archived training labels and selected depth. Original models and scientific protocol remain unchanged. Tree reconstruction is not the original serialized model. Students may use AI as tutoring/writing aid subject to institutional rules and disclosure; require understanding, evidence checking and substantive contribution. No public raw results. New visualization scripts need local execution verification; manuscript/slides unchanged.

## Student delivery acceptance

Added students.prepare for exact archive validation, automatic input discovery, six required tutorial commands, output checks and private packages with source snapshot, direct dependency versions and precomputed fallback. Fixed E1 allocation-loss example selection to use the smallest size with a loss. See students/RELEASE.md. Automated local execution and manual inspection remain pending; no scientific code changes or public raw data.

### Student release hotfix

First local acceptance confirmed all three original ZIPs by SHA-256, CRC and KIOS schema, then stopped at an IndentationError in students.visual introduced by removal of the size filter. Corrected the affected loop indentation and added compilation of all student modules to preparation preflight. Actual full release and visual review remain pending. No scientific code changes.

### Simplified student experiments

Renamed teaching materials as guided experiments, simplified each to three short visual/conceptual observations and a 100–150 word discussion using one figure. Manual calculations, CSV inspection, advanced metrics and simulation reproduction are optional. Aligned README, concept guide, package instructions and release checklist. No changes to scientific scripts or numerical acceptance criteria. Regenerate private packages after this documentation revision; local acceptance remains pending.

### Student experiment documentation and open discussion

Replaced the simplified questionnaire with detailed experimental documentation (scientific motivation, design, methods, metrics, figure interpretation, limitations) and open-ended written result discussions. Participants choose evidence and interpret it; no required questions, answer key, word quota or predetermined conclusion. Aligned package instructions and acceptance checklist. No scientific algorithm changes or numerical acceptance changes. Regenerate packages at current commit; local execution and manual acceptance remain pending.

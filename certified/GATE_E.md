# Gate E — WGRS scoped exploratory experiments

Central RQ: Under which conditions does joint function grouping and service placement in the IoT computing continuum provide latency improvements that justify the additional computational cost of decision-making?

Scope is WGRS, not a claim of state-of-the-art superiority. KIOS is the main benchmark, WfCommons and synthetic Gates A–D remain complementary evidence. Preserve the latency-only model and its assumptions in GATE_D1.md. No new physical measurements, global optimality or aggregate resource guarantees. Previous KIOS experiments remain unchanged: the new optional pool grouping=False flag restricts the generator to singleton partitions only; default behavior unchanged.

## E1 — joint grouping and placement

All 25 KIOS graphs, C1, midpoint bandwidth, arrival ratio .1 or 1, batches 6 or 24: 100 contexts. Four arms:
- fixed: single ungrouped latency-greedy placement (first existing singleton seed), no optimization search.
- group_fixed: same original per-task placement; allow only feasible nonbranching chain contractions on the same device. All singleton and grouped candidates capped at 128, usually smaller. No network transfer is saved by contracting already colocated tasks; effects come from scheduling granularity and quantization. This is a controlled grouping-only ablation, not a general grouping-first optimizer.
- placement_only: singleton-only pool, original placement policies and seeded perturbation, up to 128 distinct candidates.
- joint: original mixed grouping/placement pool, up to 128 distinct candidates.

Compare joint vs placement_only with same maximum candidate count and shared seed, but distinct pools and potentially different actual counts. No claim of nesting or that the joint pool is automatically better. Report fixed and grouping-only as practical restricted baselines, not equal-size factorial arms. All arms include the same fixed baseline candidate. Report union optimum only as descriptive reference over the union of generated pools. No global optimum. Additionally expand each grouped joint candidate into singleton tasks on precisely the same assigned devices, simulate the matched counterfactual independently; differences isolate model-level grouping at fixed placement (including event tie ordering and rounding), not empirical fusion overhead savings. Record every pair, not only improvements. All arms use the same DES; nontrivial pools optimized by exact progressive search. Independently regenerate each timed pool, one warm-up, three randomized paired trials. Timing includes generation and decision, not offline oracle or matched-counterfactual computation. Fixed baseline evaluates one candidate (a simulated latency estimate); note its generator uses the existing singleton seed machinery, so its timing is not an optimized implementation of an instantaneous deployment rule.

Primary comparisons: per-context relative latency improvement of joint over placement_only/fixed, management-time difference, candidate counts, negative outcomes; matched-pair grouping effect. Optional derived break-even analysis: additional management ms divided by reduction in modeled mean response ms, with explicit sequential amortization assumption and no claim of deployment cost measurement. Do not conflate application latency with optimization wall-clock time.

## E2 — budgets and learned seeding

Use all 25 original KIOS graphs with graph-disjoint split by source instance suffix per size: train 1,2,3 (15 graphs), validation 4 (5), test 5 (5). C1/C2, midpoint, both arrival ratios and batches: 120 train, 40 validation, 40 test contexts. All candidates of the same original graph remain in one split. Previously explored source corpus: this is exploratory held-out ranking evaluation, not independent scientific confirmation. No tuning based on test outcomes.

Four methods on the same joint candidate pool:
- progressive: exact lazy LB1–LB4 search.
- analytic_seed: simulate the best candidate by CP + fluid backlog proxy, then exact progressive search.
- learned_seed: same procedure but RandomForestRegressor predicts log latency residual relative to the analytical proxy.
- eager: eager LB4 best-bound search.

Model features are online structure, CPU/link loads, CP, LB2, context; no simulator labels, candidate IDs, future timing or workflow IDs in feature vectors. Training labels are DES latency, not physical measurements. Two predeclared depths 6/12, 24 trees, min leaf 3, single CPU thread, deterministic seed; validation selection by mean top-1 regret, no test-based selection. Record feature vectors, labels and validation fit times. Analytical baseline computes only its required proxy. Online inference, generation, bounds, simulation and trace instrumentation all timed. Seed is evaluated exactly; learned score cannot prune or certify. Every recorded incumbent certificate checked against independent exhaustive oracle using integer comparisons.

Count budgets 1,3,5,13,full; target gap 0,5,10%. Time budgets 10,25,50,100,250 ms. Run exact search and replay completed action checkpoints: first sufficient certificate or budget exhaustion, whichever occurs first. No completed incumbent by time budget means no decision, not zero regret. This is instrumented anytime replay, not a hard deadline guarantee. Count budget stops immediately on reaching cap even if later refinements could improve the certificate. Report decision availability, certificate rate, conditional regret alongside availability, actual gap, worst case, exact completion time and evaluation counts. Aggregate technical repetitions within context and group by original graph; do not treat candidates or contexts as independent graphs. No assumption ML improves performance; retain deterministic baseline if not.

Quick: E1 one instance per size (suffix 1), C1, ratio .1, batch 6, cap <=32. E2 suffix 1 train/4 validation/5 test, C1, same load and cap; quick uses 12 trees. Both include prior source audit and mathematical sanity tests from Gate D.1. Full follows only after quick passes.

Commands:
    python -m certified.gate_e --quick --out study_outputs/v3_e_quick
    python -m certified.gate_e --out study_outputs/v3_e

Optional --stage e1/e2 for independent outputs. Empty output directories required. Existing requirements-study.txt environment. No new dependencies. Store outputs privately. Full produces e1_candidates.csv, e1_timing.csv, e1_contexts.csv, e1_matched.csv (when any grouped pairs), e2_dataset.csv, e2_validation.csv, e2_contexts.csv, e2_traces.csv, e2_outcomes.csv, report.json.

Student tasks (2–4 hours initial each, no deadline during holidays):
- Gabriel: inspect two graph sizes and matched grouped/ungrouped pairs, explain one gain and one loss or absence of loss; reproduce a small E1 subset and write a short analysis.
- Nicolas: compare placement_only and joint using paired latency and management time, identify when additional search cost is justified and where it is not; reproduce a small subset and write interpretation.
- Ana: inspect validation-only ranking results and online features; compare learned/analytic seeding using designated test results after freezing choices. Do not tune on test. Explain inference costs and certificate independence, including negative outcomes.

Participation should be substantive, not merely nominal; attribution and authorship depend on actual contributions, review and approval. Coordinator performs integration and scientific audit. No new slides or manuscript edits in this gate.

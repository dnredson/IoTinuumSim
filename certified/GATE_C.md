# Gate C — incremental value of learned ranking

Exploratory pilot. Gate B.1 is the deterministic reference; no claim that ML improves it is made in advance. This stage does not change the simulator, candidate generator, bound formula, or student tutorials. Certificates concern only the explicit finite pool and quantized deterministic objective.

## Question and design

Can a learned ranking improve incumbent quality, certificate attainment or end-to-end decision cost under matched evaluation or elapsed-time budgets? Compare eight methods:
- random (one seeded permutation per context);
- analytic (queue-free path plus fluid bottleneck penalty);
- best_bound (eager LB4 order);
- direct (random forest predicts log mean latency);
- residual (same family predicts log latency minus log analytic estimate);
- progressive (unchanged Gate B.1 search semantics, instrumented);
- progressive_analytic (simulate analytic best first, then progressive refinement);
- progressive_residual (identical seeding mechanism with residual model).

The first five use the same eager LB4 pruning and certificate; the last three use lazy mathematical refinement. In seeded progressive, the initial candidate may be simulated without reaching LB4, but no score is used for pruning. A poorly ranked candidate can waste budget, never invalidate a certificate. No model changes the candidate pool, feasibility, simulator or lower bounds. Compare residual to direct, best_bound and analytic; compare progressive_residual to progressive_analytic and unseeded progressive. Do not select the fastest method separately on each test context.

Training graph realizations: rep 10–13; validation: 14; test: 15–16. Groups are (rep, topology, functions); all contexts of a graph remain in its split. Sizes 6/24/96 and three topologies; intervals 20/200 ms; batch 6/24. Training and validation nominal only; test nominal and paired stress. Default 36/9/18 independent demand realizations, 144/36/144 contexts, cap 128. Seeds differ from Gates B/B.1. Quick is a functional smoke test (rep 10/14/15, sizes 6/24, one interval and batch, cap <=32); not independent confirmation and not comparable to full results.

Features derive from candidate structure, context, resource demand, LB1/LB2 and analytical estimate; no simulator outputs or candidate ID as inputs. Both learning models use identical features, RandomForestRegressor, 48 trees, min_samples_leaf 3, depth 8 or 16. Select depth independently on validation only by average regret of top-1 and top-3 predicted alternatives (proxy without pruning). Train on train only; do not refit or tune from test. Record training times and all validation scores. Stress is a compound capacity shift, not a single-factor causal effect. All parameter values are still synthetic.

## Measurement

Each timed method independently generates the same ordered pool, calculates its own scores and bounds, simulates candidates and records completed checkpoints. Exact search runs to a zero gap; offline replay of the same action prefix gives count budgets 1/3/5/ceil(10%)/all and target tolerance 0/5%. Replay stops at first budget exhaustion or certificate, whichever occurs first. There is no extra post-budget refinement for these count-budget results. At elapsed-time budgets 5/10/25/50/100 ms use the last completed incumbent checkpoint not exceeding the budget, or the first sufficient certificate if earlier. If none exists, report no decision, not zero regret. This is an instrumented anytime trace replay, NOT a hard real-time implementation or a guarantee that a deployed scheduler can interrupt an operation by the deadline. Trace instrumentation is included; timestamps are recorded at completed action checkpoints, not process-return time. Generation and inference overhead are included; offline training and oracle labels are excluded from decision time and recorded separately. No timing comparison against uninstrumented Gate B.1 measurements.

Randomized method order within each trial, one warm-up per method/context, three technical repetitions by default. Exact oracle is computed separately and never supplied to online run. Audit every trace checkpoint by integer cross multiplication against oracle. Record raw dataset with labels and features, validation selection, contexts, traces, budget outcomes, per-context technical summaries and aggregate summaries. LB counts refer to explicit search-level refinements only; calculations reused for feature extraction may not appear in counts, but their time is included.

Primary exploratory comparison: actual regret at 1/3/5 evaluations, certificate rate at 5% tolerance, and decision availability and certificate rate under matched time budgets. Report conditional regret only alongside availability (missing decisions are not successes). Secondary: exact completion time, number of simulations, worst observed regret, stress shift, training overhead. Summarize timing repetitions per context first; group-correlated contexts must not be treated as independent. No significance claim or model selection from test results; a later frozen campaign uses fresh groups and independently justified parameters. If ML gives no clear benefit after including its overhead, retain deterministic progressive as the main algorithm and report the negative result. Do not keep tuning this test split.

## Run

From repository root, existing requirements-study.txt environment:

    python -m certified.validate_c
    python -m certified.gate_c --quick --out study_outputs/v3_gate_c_quick
    python -m certified.gate_c --out study_outputs/v3_gate_c

Output directories must be empty. Keep raw results private. Full campaign is CPU-only; no GPU required. All exact assertions must pass. Literature and proof review, physical calibration, quantization sensitivity and final independent confirmation remain open.

## Dataset schema correction

Feature export columns are prefixed with `feature_` to keep them distinct from context metadata (`functions`, `batch`, `interval_ms`). This fixes a duplicate-key error during dataset construction. Training arrays, splits, simulation, search and protocol are unchanged. The validation script now exercises dataset construction and checks feature export against the training array.

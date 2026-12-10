# Gate B — scale, exact arithmetic and measured decision cost

Exploratory engineering gate; not a confirmatory study and not a novelty claim. Gate A is retained unchanged. Before final submission, independent proof/code review, literature audit, parameter justification, held-out graphs and physical validation remain required.

## Model and certificate

The Gate B engine uses integer microsecond ticks. Convert each primitive CPU duration (including overhead), serialization, propagation and interarrival interval from decimal inputs to a rational value and round up to a tick. CPU and link resource queues match the v2 FIFO semantics, empty initial state, deterministic identical requests. Sum of response times is an integer; minimizing it is equivalent to minimizing mean response time for fixed batch size. The four bounds from Gate A are computed as exact rational sums, then rounded UP to integer ticks (valid because the objective is integer). No floating-point margins are needed. Pruning and tolerance decisions use integer cross multiplication. The proof applies only to the quantized model, not unquantized hardware or changing conditions. Quantization sensitivity and equivalence against v2 on exactly representable primitives are still validation tasks.

Best-bound search sorts by the selected bound; when the minimum remaining bound is at least the incumbent, exact optimality is certified. With a positive tolerance, the certificate is checked without floating-point arithmetic. On budget exhaustion report achieved gap, not the requested tolerance. No learned scores or precomputed oracle values enter measured online search.

## Design

Independent seeded work/payload realizations: 2 per topology and size by default. Topologies linear, branch and repeated fork-join; 6/12/24/48/96 functions. Nominal/stress profiles as v2, network multiplier 1; arrival intervals 20/200 ms; batch 6/24. Full default: 240 contexts, 30 distinct graph realizations. Contexts from one graph are correlated; timing repetitions are not statistical replicates. Factorial context levels are exploratory and synthetic, not calibrated. No new demand scale or network factor sweep in this gate.

Generate partitions by contracting nonbranching paths with max sizes 1/2/3/4/6 and thresholds 0/0.1/0.25/0.5/1 MB. Feasible placement seeds use cloud, edge, fixed Fog, latency and load-aware heuristics. Deduplicate exact partition + placement; fill larger pools with seeded local perturbations of one to three service locations around feasible seeds. Cap attempts; never duplicate to meet a quota. Prefixes 16/64/128 are nested candidate pools. The optimizer certifies ONLY these finite pools; not all possible partitions or placements. Pool construction order favors systematic seeds first, so pool size and composition change together; inspect the composition before claiming general scalability. Report actual pool size. Generated candidates can be poor; savings alone do not prove usefulness. Compare absolute objective values across pool sizes.

## Evaluation

- Analytical checks via certified.validate_exact.
- Full pool: run exhaustive simulation and LB4 best-bound search in randomized paired order, three trials after one initial warm-up; verify exact equality and repeatability. Each method receives the same prebuilt plans; add the measured common pool preparation time to both totals. This is a paired single-host microbenchmark, not a deployment-time SLA. Record raw search and common generation times. Method-specific bound construction, sorting and simulation are included. No disk writes in timed calls. Warm-up only on first context; record host and versions, avoid other loads; repeat on another host before broad claims.
- Offline replay: compare LB1/LB2/LB3/LB4 at each nested cap, tolerances 0/1/5/10%, budgets 1/3/5/ceil(10%)/all (deduplicated per pool). Replay uses cached oracle only for evaluator, not ranking. Exact integer assertions enforce LB <= objective, certified lower <= optimum <= incumbent, and regret <= certified gap. No timing conclusions from replay. Save all raw rows.
- Report median paired total speedup per context, distributions by size/profile, evaluation counts, bound tightness, certificate attainment and regret under budget. Do not treat 240 contexts as 240 independently generated graphs. No inferential claims from this exploratory gate; use cluster-aware analysis and independent graph groups in a later frozen study.
- Gate B acceptance is zero mathematical invariant failures. Engineering merit depends on total cost including candidate generation, not just number of simulations. If savings do not translate into time reduction, investigate overhead or improve implementation rather than hide results.

## Commands

From repo root:

    python -m certified.validate_exact
    python -m certified.gate_b --quick --out study_outputs/v3_gate_b_quick
    python -m certified.gate_b --out study_outputs/v3_gate_b

Quick uses six contexts, one graph realization per topology/size, but the same candidate caps and exact checks. For a preliminary smaller full design use --caps 16 32 64 and --timing-reps 1, explicitly label it reduced. Full design can be compute intensive on large DAGs; do not extrapolate timing from quick. All commands are CPU-only and use Python standard library. CSV outputs and report are ignored under study_outputs.

## Remaining gates

Audit V2 raw outliers (not yet available); review exact simulator independently and quantify discretization error; review closest full-text literature including bound-based scheduling and ordinal/multi-fidelity optimization; calibrate using measured microbenchmarks; then Gate C residual learning under same budgets and candidate pools, with ML only ranking and no effect on bound validity. Compare pure analytic ranking, lower-bound ranking, learned ranking, and randomized matched-budget controls. Do not presume ML benefit. Freeze final protocol before new graph groups and physical check. WGRS remains the intended venue; main track only after evidence and novelty review.

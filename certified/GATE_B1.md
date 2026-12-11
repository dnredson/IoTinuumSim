# Gate B.1 — equivalent implementation and progressive bound refinement

Exploratory engineering comparison, not independent scientific confirmation. Gate B (d21069b1ec37dde7ea3b9f768c38011c86f1bf3c) is retained. Gate B's observed reduction in simulation count did not establish a general end-to-end speedup. The supervisor approved this gate before adding learned ranking.

## Changes and mathematical equivalence

- Per-scenario generation caches: reuse DAG adjacency, route quantization and CPU duration computations. Keep the exact same seed ordering, partitions, placements, perturbations and attempt limit. Differential comparison requires equality of complete ordered Plan objects, not only candidate counts. No shared cache between methods or trials.
- Let M be the least common multiple of positive CPU slot counts. Multiply all primitive integer times and normalized resource demands by M. Each CPU demand is its integer busy-time sum times M/slots; links have capacity one. All LB1–LB4 terms can now be computed exactly using integers. Divide by M and round up once after summation. This is algebraically equivalent to the reference Fraction formulation; no approximation, tolerance or new latency model.
- Eager implementation computes LB4 directly, without separately evaluating LB2 and LB3.
- Progressive best-first search starts with LB1 for every candidate. The heap stores one valid bound per unevaluated candidate. Refine the smallest bound to the next level and reinsert; simulate only at LB4. Stop when the incumbent and minimum remaining bound certify the tolerance, or the simulation count reaches the budget. The lower bounds remain valid even when some candidates have not been refined to LB4. At a restricted budget, the reported gap can be weaker than eager search, because refinement stops immediately on reaching the evaluation budget. This is an explicit trade-off, not a violation. Positive tolerance can also stop with a weaker but sufficient certificate. Full-budget exact search must recover the same optimum. Sorting ties by candidate index gives the same detailed evaluation order as eager LB4 for candidates actually simulated. No learned ranking in this gate.
- The proposed adaptive selection of search algorithm is deferred: any selection rule must be trained/calibrated only on development groups and tested separately. Do not choose per-scenario fastest method using its observed test timings.

## Protocol

Five methods: original exhaustive, original certified, cached exhaustive, cached eager LB4, cached progressive. Compare the new certified methods primarily against cached exhaustive so that common generation optimization is not counted as an algorithmic benefit. Also report original methods for engineering attribution. Every timed execution independently generates the pool and searches it. No reused labels, bounds or caches. One untimed warm-up per method/context; randomize method order separately per trial using a deterministic seed. Record generation, decision and total wall-clock milliseconds; equality assertions, reference exhaustive oracle, output writes and hashing are outside measured intervals.

Default design reproduces Gate B contexts (30 graphs, 240 contexts, cap 128, 3 timing repetitions per method = 3600 measurements). This is deliberate paired engineering comparison, not new independent evidence. Quick mode: six contexts. --start-rep 2 with --reps 2 can add development realizations, still exploratory. Use the same host, idle workload and power profile. Report median paired ratios within contexts, distributions by size, and counts of each bound refinement. Timing observations are technical repeats, not independent graph samples. No inferential claims before the final protocol. A second host is desirable.

Budget tests (1,3,5,all, deduplicated; tolerance 0 and 5%) are untimed online checks and record regret, achieved gap and refinement counts. The benchmark uses reference oracle only outside timing, for validation; verify exact objective and all bounds, gap and candidate identity. Full optimum means the minimum over the explicit finite pool and quantized deterministic DES, not the real world or all possible groupings.

## Commands

From repository root:

    python -m certified.validate_b1
    python -m certified.gate_b1 --quick --out study_outputs/v3_gate_b1_quick
    python -m certified.gate_b1 --out study_outputs/v3_gate_b1

Outputs: report.json, contexts.csv, timing.csv, per_context.csv, budget.csv, summary.csv. Output directories must be empty to avoid overwriting evidence. Standard library only. Keep raw outputs private.

## Acceptance and decision

All differential and certificate assertions must pass. Report all timing results even if negative. Do not require an arbitrary speedup for mathematical validity. If progressive refinement costs more than eager evaluation, retain eager as the main deterministic baseline for Gate C; report progressive as an ablation. If neither improves on cached exhaustive, analyze overhead before any performance claim. Gate C is next only after local Gate B.1 analysis. Preserve the v2 student tutorials and the manuscript for now. Literature full-text review, proof review, parameter calibration, discretization sensitivity and independent confirmatory data are still required.

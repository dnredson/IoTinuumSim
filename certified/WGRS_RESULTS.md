# WGRS — consolidated exploratory evidence (2026-12-12)

## Status and provenance

Algorithm development is closed after E3. This is a descriptive synthesis of completed local simulations, not a confirmatory campaign or a claim of superiority over literature. Original result archives stay private. Reopened the uploaded archives, recomputed external and E1 candidate minima, checked recorded bounds, matched timing repetitions and compared E3 selected-pool results to stored optima. No simulator rerun in this review. E3 does not export every oracle candidate value, so its 10,240 candidate audit is a run-reported count, not independently recomputed here. All runs used a single Windows host and Python 3.12.10; technical repetitions are not independent workloads. Untracked local scripts were recorded in run reports; do not describe the working tree as clean.

| Archive | Run commit | SHA-256 |
|---|---|---|
| IoTinuumSim_v3_gate_a.zip | ec70fd2497355e92751bc162436952b36ec20054 | 2f375d2d8c873554eb86a9eba4957a5501affac392d824c441e5861614d8815b |
| IoTinuumSim_v3_gate_b.zip | d21069b1ec37dde7ea3b9f768c38011c86f1bf3c | 8bd9093d5887dee73a35652a83ddc1906fe07a119a437e300eea222eb7ce69d8 |
| IoTinuumSim_v3_gate_b1.zip | a56323012dd62e2841e198b4fbddf1a1bf0b291c | 6dba92c8c1f794f41a8a39d6b9044c856d4aa22109c067ea17ffd41fe9088d11 |
| IoTinuumSim_v3_gate_c.zip | 9a809270f7fd4863ff3f1480ed6ad56969bbd065 | e5c97cd9d4394b3b2c92d82498f2229c3e7203bc414e1420be6cbe11df8dec7c |
| IoTinuumSim_External.zip | ce542ce11fbe5a05c084599ebb0c0ed912fcadcc | 3f76f654b729c02d603677c978bd356d8e18de7d0056c37e3ac0ce44b26315f6 |
| IoTinuumSim_v3_e.zip | 43c400cf2b53840ce578edbc0127c93ae7ecd0b5 | 21fd27587bf6069ab7ffb637b6547a0b2518db06f63b3aff9b4bf81109f92ab3 |
| IoTinuumSim_v3_e3.zip | f70dc6f3364021665ba43136079a2bd56725ba86 | b91ea8a09c01983bdcc339548d3d37299a21ea02c8a79aff9514ada1cffa90ad |

## Research question and three manuscript experiments

Under which conditions does joint function grouping and service placement in the IoT computing continuum provide latency improvements that justify the additional computational cost of decision-making?

I. E1: practical restricted grouping/placement alternatives and matched assignment ablation.
II. B1 and D0/D1: exact progressive search vs same-pool optimized exhaustive; E2 count/time budget outcomes.
III. E2/E3: incremental benefit of learned seeding and pre-search strategy selection. Negative results are retained.

### I. Joint optimization (E1)

KIOS, 25 original graphs, C1, midpoint bandwidth, arrival ratios .1/1, batches 6/24, 100 contexts, cap128, 3 randomized paired repetitions. 26,036 candidate rows across four arms. Fixed and group-fixed are restricted controls, not equal-size pools. Joint and placement-only have the same cap but different, non-nested candidate sets. Both use exact progressive search; no global optimum claim.

Relative modeled mean-latency gain = 100*(placement-only - joint)/placement-only; compute per context before aggregating. Management difference = median joint wall time minus median placement-only wall time per context. From e1_contexts.csv, e1_candidates.csv, e1_timing.csv:
- 81 wins, 19 losses, no exact ties. Median gain 3.81764%, mean 7.25695%, range -35.55621% to 78.14383%. 20/25 original graphs have positive median gain over their contexts. Contexts are not independent graphs.
- Median additional management time 1.2594 ms. 41 contexts improve both latency and management time; 40 improve latency at higher cost; 2 worsen latency at lower cost; 17 worsen both.
- Accounting score J=L+T (mean modeled response ms + median measured management ms) favors joint in 76/100. This is a defined scalar comparison, not observed deployment time or batch makespan. Keep L and T separate. Sensitivity J=L+T/H may be discussed as an amortization convention, not a physical concurrent execution model.
- Median latency gain by graph size: 10: 1.791%; 20: 7.832%; 30: 4.057%; 40: 3.416%; 50: 3.805%. Five graphs per size; avoid causal size claims.
- e1_matched.csv: 9,304 grouped candidates expanded at identical per-task device assignments. 2,347 improved, 6,061 tied, 896 worsened; 263 >1% improvement and 293 >1% deterioration. Already-colocated tasks do not save network traffic by fusion in this model. No KIOS invocation overhead assumed; scheduling granularity and rounding are responsible for modeled differences. Do not equate these with actual runtime compiler gains.

### II. Search cost and decision quality

| Campaign | contexts | candidates at cap128 | progressive simulations | avoided | median paired total speedup |
|---|---:|---:|---:|---:|---:|
| B1 synthetic | 240 | 30,720 | 4,419 | 85.62% | 2.74836 |
| D1 KIOS | 600 | 76,800 | 26,518 | 65.47% | 2.21872 |
| D0 WfCommons | 216 | 27,648 | 9,009 | 67.42% | 2.19993 |

B1: identical Gate B graphs used for engineering comparison. per_context.csv: original exhaustive 156.00345 ms, original certified 141.748 ms, cached exhaustive 73.768 ms, eager 24.5819 ms, progressive 22.50135 ms (global medians, not ratios of paired medians). Eager and progressive both require 4,419 simulations; LB4 computations 30,720 vs 4,808. Progressive vs cached exhaustive paired median 2.74836; the original certified method is slower against the optimized control (0.52921x). Report fair control, not inflated speedups against original implementation.

D0/D1: 104,448 candidate-context rows; verified 0 < LB1 <= LB2 <= LB3 <= LB4 <= actual, no duplicate grouping/placement within a context, and candidate minima equal recorded optima for all 816 contexts. All 7,344 timing rows agree with context optimum. 809/816 contexts have median paired speedup >1 (593/600 KIOS, 216/216 WfCommons); 68,921 detailed simulations avoided across one exact search per context. Do not add E1 or B counts as independent data; workloads/settings overlap. WfCommons accepted 27/42, 25 SRASearch and 2 Montage; missing task core count and modeled normalization constrain validity. KIOS preserves task costs and eligibility in a latency-only adaptation, not original MILP objective/constraints. Average LB2/actual ratios: KIOS 59.7468%, WfCommons 69.1937%. No blanket claim of every scenario speeding up.

E2 anytime: test 5 original graphs (40 contexts), 3 trials per method. With target gap <=5% and count cap5, all methods mean actual regret 1.419985%, certification rate 10%; with cap128, actual regret 0 and target certification 100%. Regret is oracle-based, gap is available online. At 25/50/100/250ms, progressive 5% certification rates 24.17/41.67/58.33/80%; availability 42.5/79.17/90.83/100%. At 10 ms certification 0%, availability 10%. Denominator all 120 context-trial pairs per method. Time budgets replay completed checkpoints; no hard deadline claim. Absence of decision is not zero regret. Count budgets stop at simulation cap even if further refinements could improve a certificate.

### III. Learning

E2: KIOS graph-disjoint train/validation/test 15/5/5 graphs (120/40/40 contexts, 15,360/5,120/5,120 rows). After one simulation, mean oracle regret analytic 3.78463%, progressive/eager 4.80506%, learned 8.01887%. After five, all 1.419985%. Learned seeding did not yield consistent improvement; never use predictions for pruning. Gate C synthetic is supportive development evidence, not the principal evaluation.

E3: same graph suffix split, train 60 and validation 20 C1 contexts; test 40 C1/C2 contexts, five original graphs, 600 timed trials. Certificate of selected pool always equals its recorded oracle optimum. Union optimum is offline reference; selected-pool certificate does not extend to union. per_context.csv:

| Method | mean union regret (%) | median total ms | simulations summed across 40 contexts |
|---|---:|---:|---:|
| always placement | 5.36828 | 32.42695 | 1694 |
| always joint | 3.24497 | 63.76620 | 2062 |
| heuristic | 3.24497 | 61.76060 | 2062 |
| decision tree | 3.73404 | 71.52060 | 1955 |
| random forest | 3.56336 | 69.78020 | 1790 |

Both learned selectors choose joint in 32/40; heuristic selects joint in all 40. RF reduces 272 simulations vs always joint (13.19%) but not overall cost consistently. Under J=L+T, mean per-context relative excess vs always joint is +2.70738% placement-only, +0.49118% tree, +0.32783% RF. Heuristic makes identical choices to always joint; slight timing differences are noise, not a meaningful quality gain. Train labels favor joint in 44/60; validation all 20 favor joint. Small and imbalanced graph split, prior use of corpus, and graph-level invariant choices limit interpretation. Do not claim ML generally inferior; only no consistent incremental advantage in these evaluations.

## Reporting rules

Main figures: E1 paired latency gain vs management cost (quadrants), II paired speedup and avoided simulations per dataset, E2 availability and certificate rate vs budget, III learned vs deterministic comparison (compact table). Show unfavorable cases. Report median paired ratios, actual candidate counts and technical repetitions. No pooling contexts as independent graphs, no p-values treating contexts or candidates as independent observations. No physical validation, no state-of-art superiority, no general hard real-time or aggregate resource guarantees. Use exact finite-pool scope throughout. Student interpretation and independent proof review pending. 

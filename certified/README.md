# V3 Gate A — Certified service management (exploratory)

Target: WGRS 2027, with main-track reconsideration only after independent results and novelty review. This is an isolated prototype over the unchanged v2 DES. Do not replace student tutorials or manuscript findings yet.

## Problem and scope

For a finite, explicit set of feasible grouping-placement candidates, minimize mean response time of a batch of N identical requests arriving at a_i=(i-1) Delta. The simulator starts empty, has fixed CPU slots, fixed link capacities, deterministic durations, precedence constraints, no pre-release work and no background load. Every completed request has consumed all its resource demands. Grouping contracts non-branching chains only; placement is static. Certificate is relative to the enumerated candidate set and this deterministic model, not unrestricted placement, real infrastructure or unknown future workloads.

## Bound derivation (real arithmetic)

For candidate c, let P be its queue-free critical path including inputs and outputs. Let D_r be the sum of resource occupancy times per request divided by capacity (CPU core slots or link capacity 1). Let alpha_r be a common lower bound on release-to-start of ANY operation on r; beta_r a common lower bound on remaining dependency path after ANY operation on r. In the implementation CPU offsets are the minima of queue-free earliest start and downstream path length; link offsets conservatively zero.

Write T_(k) for the kth sorted absolute completion time. At least k requests must have arrived and completed, so T_(k) >= a_k + P. For any j <= k, at most j-1 completed requests could have been released before a_j. Thus at least k-j+1 of those completed requests must have consumed all their work on r after a_j+alpha_r and before T_(k)-beta_r. Capacity implies

T_(k) >= a_j + alpha_r + (k-j+1)D_r + beta_r.

Maximizing over j gives T_(k)-a_k >= alpha_r+beta_r+D_r+(k-1)max(D_r-Delta,0). The sum of completion times is invariant to completion order; subtract the sum of arrivals, divide by N. Therefore

LB = (1/N) sum_{k=1..N} max(P, max_r[alpha_r+beta_r+D_r+(k-1)max(D_r-Delta,0)]).

Taking max before averaging dominates max of averages. Setting offsets to zero recovers the ordered bound, which dominates the simple workload bound, which dominates P. This is a proof under the stated assumptions, not evidence that the technique is novel. Independently review the proof and code. Engineering floating-point tolerance is not rigorous interval arithmetic; do not claim a formally verified numerical implementation.

For evaluated incumbent U and remaining lower bounds, B=min(U,min_remaining LB), with B=U if none remain. Then B <= optimum <= U and actual regret <= 100(U/B-1) for B>0. Prune only when LB>=U, or stop when gap <= tolerance or evaluation budget is exhausted. Predicted scores may order the search but cannot prune or certify. The candidate generator itself is outside the certificate; explicit candidate scope must always be stated.

## Pilot

From repository root using the existing Python environment (no extra dependencies):

    python -m study.validate
    python -m certified.pilot --groups 9 --out study_outputs/v3_quick
    python -m certified.pilot --groups 81 --out study_outputs/v3_gate_a

New graph IDs start at 1620 (disjoint from v2); 81 groups cover all v2 topology/size/work/payload factor combinations. Two profiles, three network levels, two arrival intervals. Pool uses none, pairs and five traffic thresholds, crossed with cloud, edge, latency and fixed Fog; identical grouping/placement pairs deduplicated. This is deliberately a small pool: do not claim large-scale performance. Oracle enumerates only for offline validation; search independently calls simulator on demand. Rank by bound or v2-style analytic estimate. Budgets 1,3,5,all and tolerances 0,1,5,10%. Full-budget summaries compare stopping by certificate; raw search.csv includes budget-limited cases. Repeated calls are intentionally not a timing benchmark.

Acceptance: zero violations of bound validity or certified regret on all evaluated cases. Compare tightness and fraction of detailed evaluations saved for each profile. If certificates are generally loose, improve bounds before adding ML. If deterministic search is already effective, ML must justify additional cost under matched budget. No target is an acceptance criterion for novelty or a reason to discard negative results. Next steps: independent source/proof review, audit V2 raw outliers, calibrate model, expand/deduplicate candidate space, learned ranking and ablation. Freeze independent confirmatory protocol only after pilot.

## Literature checkpoints (not exhaustive)

- Costless, SEC 2018, DOI 10.1109/SEC.2018.00029: joint fusion and placement already established.
- Huang, Lan and Xu, 2018, DOI 10.1155/2018/5485461: ordinal optimization with coarse and detailed simulation for MEC service selection.
- Xu and Ding, GRL-Orch, DOI 10.1109/TSC.2026.3724938: joint fusion and placement via graph RL; full text still required.
- Heinlein et al., preprint arXiv:2612.15144 (2026-12-09): optimization-based workflow placement, stochastic selection and memory-aware decomposition; inspect full text before novelty claim.
- Joint Task-Server Lookahead Scheduling for DAG Workflows in Heterogeneous Computing Power Networks, Applied Sciences 16(23), 11641 (2026): critical-path lower bounds already used in DAG scheduling; compare scope and objective.
- Linearize, Predict and Place, SEC 2019: data-driven placement of edge DAG operators considering colocation and rate.

No first-of-kind claim. A specific finite-batch lower bound and its practical utility remain a research hypothesis.

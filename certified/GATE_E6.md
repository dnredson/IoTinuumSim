# E6A — reference-load and finite-batch calibration

Protocol committed before observing E6 outcomes. Implementation prepared,
execution pending. E1–E5 and the students' experiments are unchanged.

## Motivation and factors

E5 revealed that the earlier normalization by the aggregate Cloud CPU
duration does not capture network bottlenecks. Use a predetermined fixed
singleton plan (the existing queue-free latency-greedy E1 baseline) for
each original KIOS graph, C1 capability configuration, midpoint rates.
No optimization or ML is performed in E6A. The reference is identical
for all loads/batches of a graph, and will also define the common arrival
schedule for other strategies in a later campaign.

For each resource r, D_r = total service ticks per request / capacity.
CPU capacity is reserved slots; link capacity is one shared serialization
slot (both directions). D_max = max D_r. Set periodic interarrival
interval Delta = ceil(D_max / rho_target) ticks. Record the actual
rho_ref = D_max / Delta, as well as every resource's D_r / Delta.
This gives nominal offered load relative to the reference bottleneck,
not measured utilization, a guarantee of stability, or physical traffic
calibration. Candidate plans can have different bottlenecks.

Full factorial within each graph:
- rho_target: 0.25, 0.50, 0.80, 1.00, 1.20, 2.00. These are proposed
  diagnostic levels: comfortably below nominal capacity, approaching it,
  the demand boundary and overload; not measured agricultural rates.
- N: 6, 12, 24, 48, 96. Doubling from the old N=6 and retaining N=24
  assesses sensitivity to the finite observation horizon.
- One isolated request per graph, not redundantly crossed with rho.
- 25 graphs: 25*(6*5+1)=775 scenarios; 13,175 resource rows;
  27,925 per-request rows. All deterministic; no pseudo-replicates.
- Quick: suffix 1, five sizes, rho 0.25/0.80/1.20, N 6/24/96
  plus isolated control: 50 scenarios, 850 resource rows, 1,895 requests.

## Procedure and metrics

Each scenario must match SimPy and the uninstrumented model exactly,
including operation timestamps and resource conservation (E4/E5).
Verify the periodic bounds at the reference plan as a regression check,
not as certification of all possible plans.
Report both complete-batch utilization (including drain) and utilization
during the arrival window [0,last arrival); backlog and waiting/active
operations at the last arrival, drain duration, CPU/link wait, finite-batch
throughput, per-request latency, P50/P95/max and the mean latency of
first/last equal-size arrival cohorts (max(1,floor(N/4))).
No rate is assigned to the isolated control. An arrival-window completion
rate is descriptive only. Queue-area metrics do not decompose critical-path
latency; P95 with small N is coarse. Low nominal demand does not imply
absence of transient queues. Under overload do not expect a stationary
latency distribution. Never infer steady state solely from finite runs.

Compare N=24,48,96 at each rho below 1 using paired within-graph changes
in mean latency, throughput, utilization and cohort ratio; report the
distribution and worst cases, not just an aggregate. As diagnostics, report
fractions of graphs with relative changes <=5% and <=10% (not formal
convergence criteria). Above/equal capacity characterize backlog and
drain growth rather than demand stationary convergence. If the observed
response warrants a larger horizon, specify it before comparing strategies.
Do not pick rho or N based on joint/placement performance.

## Commands

From Linux repo root, with the same virtual environment as E45:

    git pull --ff-only
    source .venv/bin/activate
    python -m pip install -r requirements-e45.txt
    python -m certified.gate_e6 --self-test
    python -m certified.gate_e6 --quick --out study_outputs/e6_quick
    python -m certified.gate_e6 --out study_outputs/e6_full
    tar -czf IoTinuumSim_E6.tar.gz -C study_outputs e6_quick e6_full

Dataset path is unchanged. --archive overrides it. Output directories
must be empty. Inspect PASS and counts before proceeding.

Outputs: report.json, e6_reference.csv (reference Dmax, bottleneck,
placement and historical load ratios), e6_contexts.csv (scenario and
cohort metrics), e6_resources.csv (resource demand/occupancy/queues),
e6_requests.csv (individual arrivals/completions/latencies). failure.json
preserves first failure and partial output is written when available.

## Follow-up, not yet executed or selected

E6B: predefine comparison of fixed, group_fixed, placement_only, joint
using common calibrated arrivals after reviewing E6A, measure actual
candidate generation/search time separately from offline instrumentation.
E7: matched expected arrival rates with common seeded exponential
interarrival times; extend and audit the certified bounds first, or use
explicit finite-pool exhaustive evaluation. No Poisson claims from E6A.

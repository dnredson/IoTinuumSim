# E4 and E5 — proposed complementary WGRS campaigns

Status: implemented, awaiting execution on the research host. Do not report
PASS or scientific findings until the output report has been inspected.
No edits to E1/E2/E3, student packages, historical evaluators or artifacts.

## Purpose and scope

E4 independently checks the KIOS integer-time model using SimPy 4.1.1
(Environment and Timeout callbacks). Both implementations use explicit FIFO
capacity admission, dispatch waiting work before releasing successors,
and insertion-order scheduling of simultaneous events. SimPy Resource
itself is deliberately not used because its event/callback semantics can
change tie ordering. This is a differential implementation check under
the same specified model, not a comparison to a physical deployment, not
an independent validation of input profiles or of the candidate generator.
Reference: https://simpy.readthedocs.io/en/4.1.1/topical_guides/time_and_scheduling.html

E5 instruments CPU-slot and link occupancy and waiting, with legacy
objective and independent reference checks for each instrumented plan.
All observations are off-line, not optimization-time measurements.

## Run from repository root (Windows PowerShell)

    git pull
    .\.venv\Scripts\python.exe -m pip install -r requirements-e45.txt
    .\.venv\Scripts\python.exe -m certified.gate_e45 --self-test
    .\.venv\Scripts\python.exe -m certified.gate_e45 --quick --out study_outputs/e45_quick
    .\.venv\Scripts\python.exe -m certified.gate_e45 --out study_outputs/e45_full

Linux: use .venv/bin/python instead. Default original dataset path:
study_outputs/external_sources/kios/SyntheticWorkflows.zip.
Override with --archive study_outputs/student_inputs/SyntheticWorkflows.zip.
Every output directory must be empty. Use a new directory when rerunning.
No -O. No GPU needed. Do not change original input ZIP.

For separate runs: --stage e4 or --stage e5. E4 checks every candidate;
E5 alone checks each winning plan and the matched expansion of the joint
winner where grouped. Both do analytical fixtures first.
Quick checks 5 workflows (suffix 1), ratio .1, batch 6, cap 16.
Full uses the unchanged E1 design: 25 workflows, C1 midpoint, ratios
.1 and 1, batches 6 and 24, cap 128, original seed formula; 100 contexts.
E4 full should check 26,036 E1 candidates; E5 may add matched expansions
when using --stage all. Inspect the counts and report before interpretation.

## Acceptance

- Seven hand-computable microcases (single, FIFO, tied periodic arrivals,
  chain, fork/join, shared half-duplex link, two hops with propagation).
- Exact equality of each completion timestamp, every operation's submit,
  start, finish timestamps, and original legacy sum of response times.
- Work/operation conservation, interval capacity, queue area identity.
- Report FAIL and preserve partial CSVs and first failure context if mismatch.
  Never tune away mismatches. A quick PASS is not a full PASS.
- Full E5 selects minimum latency within each existing finite pool, with
  deterministic first-minimum tie breaking. Different optimal tied plans
  may have different utilization: this is one representative optimum.
  Matched expansion maintains per-function device assignment; no causal
  claim about eliminated network traffic at fixed placement.

## Outputs

report.json: status, provenance, version, scope and counts.
e4_checks.csv: candidate-level exact differential checks.
e5_plans.csv: mean/P50/P95/max latency, makespan, finite-batch throughput,
  CPU and link work/wait totals, maximum per-resource utilization,
  logical cross-device payload and hop-weighted traffic (Mbit).
e5_resources.csv: each of six CPU resources and eleven shared link resources,
  including unused ones; slot busy time, utilization, peak occupancy,
  operation count, wait sum/mean/P95/max, queued operations, time-average
  queue length and peak queue length.
e5_requests.csv: per-request arrival, completion, latency.
failure.json: first mismatch or exception with scenario identifiers.

Time units: ticks = microseconds; divide by 1000 for milliseconds.
Utilization is busy slot-ticks / (capacity * makespan) from first arrival
to final completion including drain; NOT steady-state utilization.
Throughput is completed requests / finite-batch makespan, NOT capacity.
Queue wait sums are aggregate across operations, not a critical-path
decomposition of response time (parallel tasks overlap).
Percentiles use nearest rank. P95 with 6/24 observations is coarse;
do not interpret as a reliable tail estimate. Queue peak uses half-open
intervals, so zero-duration waits/ties do not artificially inflate it.
Traffic counts original DAG edges crossing devices, counting routed hops;
no packets, retransmissions or protocol overhead. A same-device edge
already costs no network transfer without grouping. Memory/storage are
eligibility constraints, not dynamically contended resources. No energy
or physical execution validation.

## Follow-up (not implemented here)

E6: pre-specify load characterization and sensitivity using observed
bottlenecks and reference offered load, include single-request control,
and assess decision-cost amortization horizon. Do not retrofit levels to
favorable outcomes. E7: common seeded exponential interarrival samples
versus periodic schedules with matched expected arrival rate; extend and
independently audit lower bounds before any certified variable-arrival
search. These are separate from E4/E5.

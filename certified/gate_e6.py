"""E6A: pre-specified KIOS load/batch calibration, fixed reference plan only.

No candidate optimization, ML fitting, or selection of levels by gains.
All times are integer microseconds. Existing E1-E5 are unchanged.
"""
import argparse
import json
from fractions import Fraction as F
from math import ceil
from pathlib import Path
import platform
from statistics import mean
import sys
from time import perf_counter

from certified import kios as k, exact as ref, joint as j, e45 as m
from certified.gate_e45 import git, write, dump

RATES=tuple(map(F,(".25",".50",".80","1.00","1.20","2.00")))
BATCHES=(6,12,24,48,96)
QUICK_RATES=tuple(map(F,(".25",".80","1.20")))
QUICK_BATCHES=(6,24,96)
CONFIG="C1"
PROFILE="midpoint"

def demands(p):
    """Per-request service demand divided by slots, exactly in ticks."""
    cpu=[0]*len(k.CORES)
    net=[0]*len(k.PAIRS)
    for u,d in enumerate(p.placement):
        cpu[d]+=p.cpu[u]
    for _,_,route in p.edges:
        for link,duration,_ in route:
            net[link]+=duration
    return {**{("cpu",i):F(v,k.CORES[i]) for i,v in enumerate(cpu)},
            **{("link",i):F(v) for i,v in enumerate(net)}}

def calibrated_delta(dmax,rho):
    if dmax<=0 or rho<=0:
        raise ValueError("positive demand and target load required")
    # Round interval upward, so achieved nominal load never exceeds target.
    return ceil(dmax/rho)

def clip_area(intervals,end):
    return sum(max(0,min(b,end)-a) for a,b in intervals if a<end)

def observe(p,r,ds,delta):
    """Window measurements in addition to E5's complete-batch metrics."""
    n=len(r.arrivals)
    end=r.arrivals[-1]
    groups={}
    for o in r.operations:
        groups.setdefault((o.kind,o.resource),[]).append(o)
    rows=m.resources(r)
    for row in rows:
        key=(row["kind"],row["resource"])
        ops=groups.get(key,[])
        busy=clip_area(((o.started,o.finished) for o in ops),end)
        wait=clip_area(((o.submitted,o.started) for o in ops),end)
        expected=ds[key]*row["capacity"]*n
        m.check(expected==row["busy_slot_ticks"],"resource demand conservation")
        row.update(demand_ticks_per_request=float(ds[key]),
            offered_load=float(ds[key]/delta) if n>1 else "",
            arrival_window_ticks=end,
            arrival_window_utilization=busy/(row["capacity"]*end) if end else "",
            arrival_window_mean_queue=wait/end if end else "",
            # State just after the last arrival tick, using half-open intervals.
            queued_at_last_arrival=sum(o.submitted<=end<o.started for o in ops),
            active_at_last_arrival=sum(o.started<=end<o.finished for o in ops))
        if end:
            m.check(0<=row["arrival_window_utilization"]<=1,"window capacity")
    return rows

def cohort(r):
    ls=r.latencies
    n=len(ls)
    # Equal-size first/last cohorts by arrival index; never compare completion order.
    q=max(1,n//4)
    early=mean(ls[:q])
    late=mean(ls[-q:])
    end=r.arrivals[-1]
    return dict(cohort_requests=q,first_cohort_mean_ticks=early,
        last_cohort_mean_ticks=late,last_first_latency_ratio=late/early if n>1 else "",
        backlog_at_last_arrival=sum(a<=end<b for a,b in zip(r.arrivals,r.completion)),
        completed_by_last_arrival=sum(b<=end for b in r.completion),
        drain_ticks=max(r.completion)-end,
        arrival_span_ticks=end,
        window_completion_rate_s=sum(b<=end for b in r.completion)*1e6/end if end else "")

def analytical_tests():
    tests=m.self_test()
    p=m.fixture([10],[0],[])
    ds=demands(p)
    m.check(ds["cpu",0]==5 and max(ds.values())==5,"two-slot demand")
    m.check(calibrated_delta(F(5),F(".25"))==20,"low load calibration")
    m.check(calibrated_delta(F(5),F("2"))==3,"quantized overload calibration")
    r=m.compare(p,(0,3,6,9))
    rows=observe(p,r,ds,3)
    cpu=next(x for x in rows if x["kind"]=="cpu" and x["resource"]==0)
    m.check(r.completion==(10,13,20,23),"overload fixture completion")
    m.check(cpu["queued_at_last_arrival"]==2 and cpu["active_at_last_arrival"]==2,"last arrival queue")
    m.check(cpu["arrival_window_utilization"]==15/18,"arrival-window utilization")
    m.check(cohort(r)["backlog_at_last_arrival"]==4,"last arrival backlog")
    m.check(cohort(r)["drain_ticks"]==14,"drain time")
    r=m.compare(p,(0,20,40,60))
    m.check(r.latencies==(10,10,10,10),"low load fixture")
    m.check(cohort(r)["last_first_latency_ratio"]==1,"cohort equality")
    return tests+["exact_demand","calibrated_interval","window_and_backlog","low_load_control"]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path,default=Path("study_outputs/external_sources/kios/SyntheticWorkflows.zip"))
    parser.add_argument("--out",type=Path)
    parser.add_argument("--quick",action="store_true")
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    import simpy
    tests=analytical_tests()
    print("Analytical checks PASS:",", ".join(tests),flush=True)
    if args.self_test:
        return
    if args.out is None:
        parser.error("--out required unless --self-test")
    if args.out.exists() and any(args.out.iterdir()):
        parser.error("output must be empty")
    args.out.mkdir(parents=True,exist_ok=True)
    head=git("rev-parse","HEAD")
    git_status=git("status","--porcelain")
    rates=QUICK_RATES if args.quick else RATES
    batches=QUICK_BATCHES if args.quick else BATCHES
    expected=(5 if args.quick else 25)*(1+len(rates)*len(batches))
    report=dict(status="RUNNING",purpose="E6A_reference_only_calibration",
        commit=head,git_status=git_status,python=sys.version,platform=platform.platform(),
        simpy=simpy.__version__,archive_sha256=k.SHA256,quick=args.quick,
        config=CONFIG,network=PROFILE,arrival_model="periodic",ticks_per_ms=ref.TICKS,
        reference="fixed queue-free latency-greedy singleton seed",
        rho_targets=[str(x) for x in rates],batches=list(batches),
        single_request_control=True,expected_contexts=expected,analytical_tests=tests)
    dump(args.out/"report.json",report)
    scenarios=[];resources=[];requests=[];references=[]
    failure=None;current={};t0=perf_counter()
    try:
        ws=k.load(args.archive)
        if args.quick:
            ws=[w for w in ws if w.name.endswith("_1")]
        for w in ws:
            seed=280000+int(w.name.replace("_",""))*10+1
            plan=j.pool(w,CONFIG,PROFILE,1,seed,"fixed")[0]
            ds=demands(plan)
            dmax=max(ds.values())
            bottlenecks=";".join(f"{a}:{b}" for (a,b),v in ds.items() if v==dmax)
            original_cloud_ticks=ref.ticks(sum(x[5] for x in w.latency))
            meta=dict(workflow=w.name,functions=w.n,config=CONFIG,network=PROFILE,
                seed=seed,dmax_ticks=float(dmax),dmax_exact=str(dmax),
                bottlenecks=bottlenecks,cloud_reference_ticks=original_cloud_ticks)
            references.append(dict(**meta,placement="/".join(map(str,plan.placement)),
                original_rho_01=float(dmax/ref.ticks(sum(x[5] for x in w.latency)*F(".1"))),
                original_rho_1=float(dmax/original_cloud_ticks)))
            specs=[(None,1)]+[(rho,n) for rho in rates for n in batches]
            for rho,n in specs:
                delta=1 if rho is None else calibrated_delta(dmax,rho)
                current=dict(**meta,scenario="isolated" if n==1 else "periodic",
                    rho_target=str(rho) if rho is not None else "",
                    rho_actual=float(dmax/delta) if n>1 else "",
                    interval_ticks=delta if n>1 else "",batch=n)
                if rho is not None:
                    m.check(dmax/delta<=rho,"achieved load exceeds target")
                arrivals=tuple(i*delta for i in range(n))
                result=m.compare(plan,arrivals)
                # Compare every new periodic scenario to the previously certified model.
                bounds=[k.Bound(plan,n,delta).value(level) for level in (1,2,3,4)]
                m.check(0<bounds[0]<=bounds[1]<=bounds[2]<=bounds[3]<=result.total,
                        "periodic bound mismatch")
                scenarios.append(dict(**current,**m.summary(w,plan,result),**cohort(result),
                    lb4_ticks=bounds[-1],differential_status="PASS"))
                resources.extend(dict(**current,**row) for row in observe(plan,result,ds,delta))
                requests.extend(dict(**current,request=i,arrival_ticks=a,
                    completion_ticks=b,latency_ticks=b-a) for i,(a,b) in
                    enumerate(zip(result.arrivals,result.completion)))
            print("E6A",w.name,"contexts",len(specs),"bottleneck",bottlenecks,flush=True)
        m.check(len(scenarios)==expected,"unexpected scenario count")
        m.check(len(resources)==expected*(len(k.CORES)+len(k.PAIRS)),"resource count")
        m.check(len(requests)==len(ws)*(1+len(rates)*sum(batches)),"request count")
        m.check(git("rev-parse","HEAD")==head and git("status","--porcelain")==git_status,
                "repository changed while running")
    except Exception as exc:
        failure=dict(context=current,type=type(exc).__name__,message=str(exc))
        dump(args.out/"failure.json",failure)
    finally:
        write(args.out/"e6_reference.csv",references)
        write(args.out/"e6_contexts.csv",scenarios)
        write(args.out/"e6_resources.csv",resources)
        write(args.out/"e6_requests.csv",requests)
        report.update(status="FAIL" if failure else "PASS",workflows=len(references),
            contexts=len(scenarios),resource_rows=len(resources),request_rows=len(requests),
            wall_seconds=perf_counter()-t0)
        dump(args.out/"report.json",report)
        print(json.dumps(report,indent=2),flush=True)
    if failure:
        raise RuntimeError(failure)

if __name__=="__main__":
    main()

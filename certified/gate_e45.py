"""Run E4/E5 independently of student experiments (KIOS only)."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter
from certified import kios as k, exact as ref, joint as j, e45 as m

def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()

def write(path,rows):
    if not rows:
        return
    with path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def dump(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,default=Path("study_outputs/external_sources/kios/SyntheticWorkflows.zip"))
    p.add_argument("--out",type=Path)
    p.add_argument("--stage",choices=("e4","e5","all"),default="all")
    p.add_argument("--quick",action="store_true")
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--cap",type=int,default=128)
    a=p.parse_args()
    if a.cap<1:
        p.error("cap must be positive")
    import simpy
    tests=m.self_test()
    print("Analytical checks PASS:",", ".join(tests),flush=True)
    if a.self_test:
        return
    if a.out is None:
        p.error("--out required unless --self-test")
    if a.out.exists() and any(a.out.iterdir()):
        p.error("output must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    head=git("rev-parse","HEAD")
    status=git("status","--porcelain")
    cap=min(a.cap,16) if a.quick else a.cap
    report=dict(status="RUNNING",commit=head,git_status=status,
        python=sys.version,platform=platform.platform(),simpy=simpy.__version__,
        archive_sha256=k.SHA256,stage=a.stage,quick=a.quick,cap=cap,
        analytical_tests=tests,arrival_model="periodic",config="C1",network="midpoint",
        ticks_per_ms=ref.TICKS,scope="KIOS quantized finite batch; not physical validation")
    dump(a.out/"report.json",report)
    checked=[];summaries=[];resource_rows=[];request_rows=[];failure=None
    t0=perf_counter()
    current={}
    try:
        ws=k.load(a.archive)
        if a.quick:
            ws=[w for w in ws if w.name.endswith("_1")]
        for w in ws:
            config="C1";network="midpoint"
            seed=280000+int(w.name.replace("_",""))*10+1
            pools={arm:j.pool(w,config,network,cap,seed,arm) for arm in j.ARMS}
            for ratio in (k.F(".1"),) if a.quick else (k.F(".1"),k.F("1")):
                delta=ref.ticks(sum(x[5] for x in w.latency)*ratio)
                for n in (6,) if a.quick else (6,24):
                    arrivals=tuple(i*delta for i in range(n))
                    ctx=dict(workflow=w.name,functions=w.n,config=config,network=network,
                             interval_ratio=float(ratio),interval_ticks=delta,batch=n,seed=seed)
                    for arm,plans in pools.items():
                        # Same finite pools and objective as E1; no new optimization timings.
                        values=[k.simulate(plan,n,delta) for plan in plans]
                        best=min(range(len(plans)),key=lambda i:values[i])
                        selected=range(len(plans)) if a.stage in ("e4","all") else (best,)
                        chosen_result=None
                        for i in selected:
                            plan=plans[i]
                            current=dict(**ctx,arm=arm,candidate=i)
                            r=m.compare(plan,arrivals)
                            m.check(r.total==values[i],"E1 objective mismatch")
                            checked.append(dict(**current,latency_sum_ticks=r.total,
                                                operations=len(r.operations),status="PASS"))
                            if i==best:
                                chosen_result=r
                        if a.stage in ("e5","all"):
                            # Best candidate, with deterministic first-minimum tie handling.
                            targets=[(arm,best,plans[best],chosen_result)]
                            if arm=="joint" and len(plans[best].groups)<w.n:
                                targets.append(("joint_best_same_placement_ungrouped",best,
                                    j.expand(w,plans[best],config,network),None))
                            for label,i,plan,r in targets:
                                current=dict(**ctx,arm=label,candidate=i)
                                if r is None:
                                    r=m.compare(plan,arrivals)
                                    checked.append(dict(**current,latency_sum_ticks=r.total,
                                        operations=len(r.operations),status="PASS"))
                                info=dict(**current,pool=len(plans))
                                summaries.append(dict(**info,groups=json.dumps(plan.groups),
                                    placement="/".join(map(str,plan.placement)),**m.summary(w,plan,r)))
                                resource_rows.extend(dict(**info,**x) for x in m.resources(r))
                                for rid,(arrive,finish) in enumerate(zip(r.arrivals,r.completion)):
                                    request_rows.append(dict(**info,request=rid,arrival_ticks=arrive,
                                        completion_ticks=finish,latency_ticks=finish-arrive))
                    print("E4/E5",w.name,"ratio",float(ratio),"batch",n,flush=True)
        m.check(git("rev-parse","HEAD")==head and git("status","--porcelain")==status,
                "repository changed while running")
    except Exception as exc:
        failure=dict(context=current,type=type(exc).__name__,message=str(exc))
        dump(a.out/"failure.json",failure)
    finally:
        write(a.out/"e4_checks.csv",checked)
        write(a.out/"e5_plans.csv",summaries)
        write(a.out/"e5_resources.csv",resource_rows)
        write(a.out/"e5_requests.csv",request_rows)
        report.update(status="FAIL" if failure else "PASS",checks=len(checked),
            instrumented_plans=len(summaries),resource_rows=len(resource_rows),
            request_rows=len(request_rows),wall_seconds=perf_counter()-t0)
        dump(a.out/"report.json",report)
        print(json.dumps(report,indent=2),flush=True)
    if failure:
        raise RuntimeError(failure)
    
if __name__=="__main__":
    main()

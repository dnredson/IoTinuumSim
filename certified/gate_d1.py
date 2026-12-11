"""KIOS pilot: source audit, exact bounds, matched end-to-end benchmark."""
import argparse,hashlib,json,platform,random,statistics,subprocess,sys
from pathlib import Path
from time import perf_counter_ns
from collections import defaultdict
from certified import kios as k
from certified.external import write_csv
from certified import exact as ref

METHODS=("exhaustive","eager","progressive")
def git(*args):return subprocess.check_output(["git",*args],text=True).strip()
def execute(w,config,profile,cap,seed,n,delta,method):
    t0=perf_counter_ns()
    plans,parts,attempts=k.pool(w,config,profile,cap,seed)
    t1=perf_counter_ns()
    q,counts=k.search(plans,n,delta,method)
    t2=perf_counter_ns()
    return (plans,parts,attempts),q,counts,(t1-t0)/1e6,(t2-t1)/1e6,(t2-t0)/1e6

def validate(workflows):
    assert len(workflows)==25 and sum(w.n for w in workflows)==750
    assert sum(len(w.edges) for w in workflows)==1124
    assert sum(c!=0 for w in workflows for c in w.capability)==292
    # Closed-form independent sanity check: one 10 ms task, two CPU slots,
    # three simultaneous requests -> completion times 10,10,20 ms.
    p=ref.Plan(((0,),),(0,),(10000,),((),),((),),(0,),((),),((),),())
    assert k.simulate(p,3,0)==40000
    assert k.rational_bounds(p,3,0)==tuple(k.Bound(p,3,0).value(i) for i in (1,2,3,4))
    assert k.Bound(p,3,0).value(4)<=40000
    # One Mbit, Edge1 -> Cloud via Hub: lower endpoints 9 and 10 Mbit/s.
    route=k.route(0,5,k.F(1),"lower")
    assert len(route)==2 and ref.route_time(route)==211112
    checked=0
    for w in workflows:
        for config in k.CAPS:
            assert all(k.eligibility(w,(u,),config) for u in range(w.n))
            plans,_,_=k.pool(w,config,"lower",8,821)
            assert len(plans)==len({(p.groups,p.placement) for p in plans})
            for p in plans:
                assert sorted(u for g in p.groups for u in g)==list(range(w.n))
                assert all(device in k.eligibility(w,g,config) for g,device in zip(p.groups,p.placement))
                v=k.simulate(p,3,0);b=k.rational_bounds(p,3,0)
                assert b==tuple(k.Bound(p,3,0).value(i) for i in (1,2,3,4))
                assert 0<b[0]<=b[1]<=b[2]<=b[3]<=v
                checked+=1
            qs=[k.search(plans,3,0,m)[0] for m in METHODS]
            assert len({(q[1],q[2]) for q in qs})==1 and qs[0][1]==qs[0][2]
    return checked

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,default=Path("study_outputs/external_sources/kios/SyntheticWorkflows.zip"))
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--quick",action="store_true")
    p.add_argument("--audit-only",action="store_true")
    p.add_argument("--cap",type=int,default=128)
    p.add_argument("--timing-reps",type=int,default=3)
    a=p.parse_args()
    if min(a.cap,a.timing_reps)<1:p.error("positive cap/repetitions required")
    if a.out.exists() and any(a.out.iterdir()):p.error("output must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    head=git("rev-parse","HEAD");status=git("status","--porcelain");start=perf_counter_ns()
    workflows=k.load(a.archive);checked=validate(workflows)
    audit=[]
    for w in workflows:
        sinks=set(range(w.n))-{u for u,v,d in w.edges}
        discrepancies=[dict(task=u+1,source_flag=e,dag_exit=int(u in sinks))
                       for u,e in enumerate(w.exits) if e!=int(u in sinks)]
        audit.append(dict(workflow=w.name,sha256=w.sha256,tasks=w.n,edges=len(w.edges),
                          exit_flag_discrepancies=json.dumps(discrepancies,separators=(",",":")),
                          specialized=sum(c!=0 for c in w.capability),
                          max_memory_mbit=str(max(w.memory)),max_storage_mbit=str(max(w.storage)),
                          total_output_mbit=str(sum(w.output)),
                          **{f"eligible_task_device_pairs_{c}":sum(len(k.eligibility(w,(u,),c)) for u in range(w.n)) for c in k.CAPS}))
    write_csv(a.out/"source_audit.csv",audit)
    report=dict(purpose="KIOS_latency_adaptation_exploratory",commit=head,git_status=status,
        python=sys.version,host=platform.platform(),processor=platform.processor(),
        source_doi="10.5281/zenodo.10978009",source_sha256=k.SHA256,
        source_workflows=len(workflows),source_tasks=sum(w.n for w in workflows),
        source_edges=sum(len(w.edges) for w in workflows),validation_candidates=checked,
        quick=a.quick,cap=min(a.cap,32) if a.quick else a.cap,timing_reps=a.timing_reps,
        contexts=0,bound_violations=0,certificate_violations=0)
    if a.audit_only:
        (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        print(json.dumps(report,indent=2));return
    rows=[];contexts=[];candidates=[]
    for w in workflows:
        if a.quick and not w.name.endswith("_1"):continue
        cap=min(a.cap,32) if a.quick else a.cap
        # Workload scale derived solely from original cloud latencies, even
        # for tasks constrained to another layer; not a measured arrival process.
        base=sum(x[5] for x in w.latency)
        for config in ("C1",) if a.quick else tuple(k.CAPS):
            for profile in ("midpoint",) if a.quick else ("midpoint","lower"):
                for ratio in (k.F("0.1"),) if a.quick else (k.F("0.1"),k.F("1")):
                    delta=ref.ticks(base*ratio)
                    for n in (6,) if a.quick else (6,24):
                        seed=180000+int(w.name.replace("_",""))*10+int(config[1])
                        ctx=dict(workflow=w.name,functions=w.n,config=config,network=profile,
                                 interval_ratio=float(ratio),interval_ticks=delta,batch=n)
                        reference=k.pool(w,config,profile,cap,seed);plans=reference[0]
                        assert len(plans)==len({(p.groups,p.placement) for p in plans})
                        values=[k.simulate(p,n,delta) for p in plans];best=min(values)
                        for i,(p,v) in enumerate(zip(plans,values)):
                            b=k.rational_bounds(p,n,delta)
                            assert b==tuple(k.Bound(p,n,delta).value(j) for j in (1,2,3,4))
                            assert 0<b[0]<=b[1]<=b[2]<=b[3]<=v
                            assert all(device in k.eligibility(w,g,config) for g,device in zip(p.groups,p.placement))
                            candidates.append(dict(**ctx,candidate=i,groups=json.dumps(p.groups),
                                placement="/".join(map(str,p.placement)),actual_ticks=v,
                                **{f"lb{j}_ticks":b[j-1] for j in range(1,5)}))
                        contexts.append(dict(**ctx,pool=len(plans),partitions=reference[1],attempts=reference[2],
                            optimum_ticks=best,pool_sha256=hashlib.sha256(repr(plans).encode()).hexdigest()))
                        rng=random.Random(seed+n+delta)
                        methods=list(METHODS);rng.shuffle(methods)
                        for method in methods:
                            ps,q,counts,g,d,total=execute(w,config,profile,cap,seed,n,delta,method)
                            assert ps==reference and q[1]==q[2]==best
                        expected={}
                        for trial in range(a.timing_reps):
                            methods=list(METHODS);rng.shuffle(methods)
                            for position,method in enumerate(methods):
                                ps,q,counts,g,d,total=execute(w,config,profile,cap,seed,n,delta,method)
                                assert ps==reference and q[1]==q[2]==best and values[q[0]]==best
                                if method in expected:assert expected[method]==(q,counts)
                                else:expected[method]=(q,counts)
                                rows.append(dict(**ctx,method=method,trial=trial,position=position,
                                    pool=len(plans),optimum_ticks=q[1],evaluated=q[3],
                                    lb1=counts[0],lb2=counts[1],lb3=counts[2],lb4=counts[3],
                                    generation_ms=g,decision_ms=d,total_ms=total))
                        assert expected["eager"][0]==expected["progressive"][0]
                        print(f"{w.name} {config} {profile} ratio={ratio} batch={n}: "
                              f"{len(plans)} candidates, {expected['progressive'][0][3]} simulations",flush=True)
    for name,data in (("contexts",contexts),("candidates",candidates),("timing",rows)):
        write_csv(a.out/(name+".csv"),data)
    keys=("workflow","functions","config","network","interval_ratio","interval_ticks","batch")
    pairs=defaultdict(dict)
    for r in rows:pairs[tuple(r[x] for x in keys)+(r["trial"],)][r["method"]]=r
    by=defaultdict(list)
    for key,rs in pairs.items():
        assert set(rs)==set(METHODS)
        for m,r in rs.items():
            by[key[:-1],m].append((rs["exhaustive"]["total_ms"]/r["total_ms"],r["total_ms"],r["evaluated"]))
    per=[dict(**dict(zip(keys,key)),method=m,median_speedup=statistics.median(v[0] for v in vv),
              median_total_ms=statistics.median(v[1] for v in vv),
              evaluated=vv[0][2]) for (key,m),vv in by.items()]
    write_csv(a.out/"per_context.csv",per)
    assert git("rev-parse","HEAD")==head and git("status","--porcelain")==status
    report.update(contexts=len(contexts),candidates_checked=len(candidates),timing_rows=len(rows),
        median_progressive_speedup=statistics.median(r["median_speedup"] for r in per if r["method"]=="progressive"),
        wall_seconds=(perf_counter_ns()-start)/1e9)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

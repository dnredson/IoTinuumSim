"""External workload pilot, WfInstances only until KIOS schema review."""
import argparse,hashlib,json,platform,random,statistics,subprocess,sys
from pathlib import Path
from dataclasses import replace
from time import perf_counter_ns
from certified import exact as ref,optimized as opt
from certified.external import acquire,write_csv,MANIFEST
from certified.gate_b1 import execute

METHODS=("exhaustive_cached","certified_eager","certified_progressive")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cache",type=Path,default=Path("study_outputs/external_sources"))
    p.add_argument("--quick",action="store_true")
    p.add_argument("--audit-only",action="store_true")
    p.add_argument("--skip-kios",action="store_true",help="record KIOS retrieval deferred")
    p.add_argument("--cap",type=int,default=128)
    p.add_argument("--timing-reps",type=int,default=3)
    a=p.parse_args()
    if min(a.cap,a.timing_reps)<1:p.error("positive cap and repetitions")
    if a.out.exists() and any(a.out.iterdir()):p.error("output must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    started=perf_counter_ns();head=git("rev-parse","HEAD")
    audit,accepted,kios=acquire(a.cache,not a.skip_kios)
    write_csv(a.out/"source_audit.csv",audit)
    (a.out/"source_manifest.json").write_bytes(MANIFEST.read_bytes())
    (a.out/"kios_status.json").write_text(json.dumps(kios or {"status":"deferred"},indent=2),encoding="utf-8")
    report=dict(purpose="external_workload_exploratory",commit=head,python=sys.version,
        host=platform.platform(),processor=platform.processor(),arguments={**vars(a),"out":str(a.out),"cache":str(a.cache)},
        source_records=len(audit),accepted=len(accepted),excluded=len(audit)-len(accepted),
        families=sorted({r["family"] for r,s in accepted}),kios=kios,contexts=0)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    if a.audit_only:
        print(json.dumps(report,indent=2));return
    if not accepted:raise RuntimeError("No eligible WfInstances; inspect source_audit.csv")
    if a.quick:
        by={}
        for r,s in accepted:by.setdefault(r["family"],(r,s))
        accepted=list(by.values())
    rows=[];candidates=[];contexts=[]
    for r,base in accepted:
        # Rate normalized to measured aggregate reference task runtime, not
        # the original synthetic millisecond arrival range.
        scale=max(1.,sum(base.work)/1600*1000)
        for profile in ("nominal",) if a.quick else ("nominal","stress"):
            for ratio in (.1,) if a.quick else (.1,1.):
                s=replace(base,interval=round(scale*ratio,6))
                if profile=="stress":
                    s=replace(s,speed=(75.,300.,1200.),cores=(1,2,2),bandwidth=(5.,25.),overhead=5.,profile=profile)
                for n in (6,) if a.quick else (6,24):
                    seed=170000+s.group
                    cap=min(a.cap,32) if a.quick else a.cap
                    ctx=dict(path=r["path"],family=r["family"],profile=profile,interval_ratio=ratio,
                             interval_ms=s.interval,batch=n,functions=s.n)
                    reference=opt.pool(s,cap,seed);plans=reference[0]
                    values=[ref.simulate(s,p,n) for p in plans];best=min(values)
                    for i,(p,v) in enumerate(zip(plans,values)):
                        b=ref.bounds(s,p,n)
                        assert b==tuple(opt.BoundState(s,p,n).value(k) for k in (1,2,3,4))
                        assert 0<b[0]<=b[1]<=b[2]<=b[3]<=v
                        candidates.append(dict(**ctx,candidate=i,groups=json.dumps(p.groups),
                            placement="/".join(map(str,p.placement)),actual_ticks=v,
                            **{f"lb{k}_ticks":b[k-1] for k in (1,2,3,4)}))
                    contexts.append(dict(**ctx,pool=len(plans),optimum_ticks=best,
                        pool_sha256=hashlib.sha256(repr(plans).encode()).hexdigest()))
                    rng=random.Random(seed+n+int(ratio*100)+(1000 if profile=="stress" else 0))
                    methods=list(METHODS);rng.shuffle(methods)
                    for method in methods:
                        res=execute(s,n,cap,seed,method)
                        assert res[:3]==reference and res[3][1:3]==(best,best)
                    for trial in range(a.timing_reps):
                        methods=list(METHODS);rng.shuffle(methods)
                        for pos,method in enumerate(methods):
                            ps,parts,attempts,q,counts,g,d,total=execute(s,n,cap,seed,method)
                            assert (ps,parts,attempts)==reference and q[1]==q[2]==best
                            rows.append(dict(**ctx,trial=trial,position=pos,method=method,
                                pool=len(ps),optimum_ticks=q[1],evaluated=q[3],lb4=counts[3],
                                generation_ms=g,decision_ms=d,total_ms=total))
                    print(f"{r['family']} {r['path']} {profile} ratio={ratio} batch={n} pool={len(plans)}",flush=True)
    for name,data in (("contexts",contexts),("candidates",candidates),("timing",rows)):
        write_csv(a.out/(name+".csv"),data)
    assert git("rev-parse","HEAD")==head
    report.update(contexts=len(contexts),candidates_checked=len(candidates),timing_rows=len(rows),
                  bound_violations=0,certificate_violations=0,wall_seconds=(perf_counter_ns()-started)/1e9)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

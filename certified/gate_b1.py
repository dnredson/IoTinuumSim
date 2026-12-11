"""Matched end-to-end engineering benchmark for Gate B.1.

All methods regenerate the same ordered candidate pool independently per trial.
Offline oracle and equality checks are outside timed regions.
"""
import argparse,csv,hashlib,json,platform,random,statistics,subprocess,sys
from collections import defaultdict
from itertools import product
from pathlib import Path
from time import perf_counter_ns
from certified import exact as ref,optimized as opt
from certified.scenarios import make

METHODS=("exhaustive_ref","certified_ref","exhaustive_cached","certified_eager","certified_progressive")

def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()

def write(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def execute(s,n,cap,seed,method):
    t0=perf_counter_ns()
    generator=ref.pool if method.endswith("_ref") else opt.pool
    plans,parts,attempts=generator(s,cap,seed)
    t1=perf_counter_ns()
    if method.startswith("exhaustive"):
        values=[ref.simulate(s,p,n) for p in plans]
        best=min(range(len(values)),key=values.__getitem__)
        q=(best,values[best],values[best],len(plans))
        counts=(0,0,0,0)
    elif method=="certified_ref":
        q=ref.search(s,plans,n,3,0);counts=(len(plans),)*4
    elif method=="certified_eager":
        q,counts=opt.eager(s,plans,n)
    elif method=="certified_progressive":
        q,counts=opt.progressive(s,plans,n)
    else:raise ValueError(method)
    t2=perf_counter_ns()
    return plans,parts,attempts,q,counts,(t1-t0)/1e6,(t2-t1)/1e6,(t2-t0)/1e6

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--quick",action="store_true")
    p.add_argument("--reps",type=int,default=2)
    p.add_argument("--timing-reps",type=int,default=3)
    p.add_argument("--cap",type=int,default=128)
    p.add_argument("--start-rep",type=int,default=0)
    a=p.parse_args()
    if min(a.reps,a.timing_reps,a.cap)<1 or a.start_rep<0:p.error("invalid configuration")
    if a.out.exists() and any(a.out.iterdir()):p.error("output directory must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    sizes=(6,24) if a.quick else (6,12,24,48,96)
    profiles=("nominal",) if a.quick else ("nominal","stress")
    intervals=(20,) if a.quick else (20,200)
    batches=(6,) if a.quick else (6,24)
    reps=1 if a.quick else a.reps
    initial_head=git("rev-parse","HEAD");initial_status=git("status","--porcelain")
    start=perf_counter_ns();rows=[];contexts=[];budget_rows=[]
    for rep,top,size,profile,interval,n in product(
            range(a.start_rep,a.start_rep+reps),("linear","branch","fork_join"),
            sizes,profiles,intervals,batches):
        s=make(rep,top,size,profile,interval)
        seed=99000+rep*10000+size*10+("linear","branch","fork_join").index(top)
        ctx=dict(rep=rep,topology=top,functions=size,profile=profile,interval_ms=interval,batch=n)
        reference=ref.pool(s,a.cap,seed)
        plans=reference[0]
        values=[ref.simulate(s,p,n) for p in plans];best=min(values)
        for plan,v in zip(plans,values):
            b=ref.bounds(s,plan,n);st=opt.BoundState(s,plan,n)
            assert b==tuple(st.value(i) for i in (1,2,3,4))
            assert 0<b[0]<=b[1]<=b[2]<=b[3]<=v
        fingerprint=hashlib.sha256(repr(plans).encode()).hexdigest()
        rng=random.Random(seed+int(interval)+n+(1000 if profile=="stress" else 0))
        # One untimed warm-up per method per context, order randomized.
        order=list(METHODS);rng.shuffle(order)
        for method in order:
            result=execute(s,n,a.cap,seed,method)
            assert result[:3]==reference and result[3][1:3]==(best,best)
        expected={}
        for trial in range(a.timing_reps):
            order=list(METHODS);rng.shuffle(order)
            for position,method in enumerate(order):
                ps,parts,attempts,q,counts,generation,decision,total=execute(s,n,a.cap,seed,method)
                assert (ps,parts,attempts)==reference
                assert q[1]==q[2]==best and values[q[0]]==best
                if method in expected:assert (q,counts)==expected[method]
                else:expected[method]=(q,counts)
                rows.append(dict(**ctx,method=method,trial=trial,position=position,
                    pool=len(ps),generation_ms=generation,decision_ms=decision,total_ms=total,
                    optimum_ticks=q[1],evaluated=q[3],lb1=counts[0],lb2=counts[1],lb3=counts[2],lb4=counts[3]))
        assert expected["certified_ref"][0]==expected["certified_eager"][0]==expected["certified_progressive"][0]
        # Separate untimed budgeted checks; no cached oracle in online algorithms.
        for epsilon in (0,5):
            for budget in sorted(set((1,min(3,len(plans)),min(5,len(plans)),len(plans)))):
                refq=ref.search(s,plans,n,3,epsilon,budget,values)
                for method,fn in (("certified_eager",opt.eager),("certified_progressive",opt.progressive)):
                    q,counts=fn(s,plans,n,epsilon,budget)
                    i,u,b,k=q
                    assert b<=best<=u and values[i]==u and 1<=k<=budget
                    assert (u-best)*b<=(u-b)*best
                    assert q[:2]==refq[:2] and k==refq[3] and b<=refq[2]
                    if budget==len(plans):assert 100*(u-b)<=epsilon*b
                    budget_rows.append(dict(**ctx,method=method,pool=len(plans),epsilon_pct=epsilon,
                        budget=budget,evaluated=k,lower_ticks=b,incumbent_ticks=u,optimum_ticks=best,
                        gap_pct=100*(u-b)/b,regret_pct=100*(u-best)/best,certified=100*(u-b)<=epsilon*b,
                        lb1=counts[0],lb2=counts[1],lb3=counts[2],lb4=counts[3]))
        contexts.append(dict(**ctx,pool=len(plans),partitions=reference[1],
                             attempts=reference[2],pool_sha256=fingerprint,optimum_ticks=best))
        print(f"{top} n={size} {profile} interval={interval} batch={n} rep={rep}: "
              f"pool={len(plans)} exact={expected['certified_progressive'][0][3]} "
              f"LB4={expected['certified_progressive'][1][3]}",flush=True)
    keys=("rep","topology","functions","profile","interval_ms","batch")
    pairs=defaultdict(dict)
    for r in rows:pairs[tuple(r[k] for k in keys)+(r["trial"],)][r["method"]]=r
    per=defaultdict(list)
    for key,rr in pairs.items():
        assert set(rr)==set(METHODS)
        for method in METHODS:
            r=rr[method];cached=rr["exhaustive_cached"];original=rr["exhaustive_ref"]
            per[key[:-1],method].append(dict(
                total_ms=r["total_ms"],generation_ms=r["generation_ms"],decision_ms=r["decision_ms"],
                speedup_cached=cached["total_ms"]/r["total_ms"],
                speedup_original=original["total_ms"]/r["total_ms"],
                evaluated=r["evaluated"],lb1=r["lb1"],lb2=r["lb2"],lb3=r["lb3"],lb4=r["lb4"]))
    med=statistics.median
    speed=[dict(**dict(zip(keys,key)),method=method,**{k:med([v[k] for v in vv]) for k in vv[0]})
           for (key,method),vv in per.items()]
    summary=[]
    for size in ("all",*sizes):
        for method in METHODS:
            ss=[r for r in speed if r["method"]==method and (size=="all" or r["functions"]==size)]
            summary.append(dict(functions=size,method=method,contexts=len(ss),
                median_total_ms=med([r["total_ms"] for r in ss]),
                median_generation_ms=med([r["generation_ms"] for r in ss]),
                median_decision_ms=med([r["decision_ms"] for r in ss]),
                median_speedup_vs_cached_exhaustive=med([r["speedup_cached"] for r in ss]),
                median_speedup_vs_original_exhaustive=med([r["speedup_original"] for r in ss]),
                fraction_faster_than_cached_exhaustive=statistics.mean(r["speedup_cached"]>1 for r in ss),
                mean_evaluations=statistics.mean(r["evaluated"] for r in ss),
                mean_lb4=statistics.mean(r["lb4"] for r in ss)))
    assert git("rev-parse","HEAD")==initial_head and git("status","--porcelain")==initial_status
    for name,data in (("contexts",contexts),("timing",rows),("per_context",speed),
                      ("budget",budget_rows),("summary",summary)):
        write(a.out/(name+".csv"),data)
    report=dict(purpose="gate_b1_exploratory_engineering",commit=initial_head,git_status=initial_status,
        python=sys.version,host=platform.platform(),processor=platform.processor(),
        arguments={**vars(a),"out":str(a.out)},contexts=len(contexts),
        candidates_checked=sum(r["pool"] for r in contexts),timing_rows=len(rows),
        budget_rows=len(budget_rows),bound_violations=0,certificate_violations=0,pool_mismatches=0,
        summary=summary,wall_seconds=(perf_counter_ns()-start)/1e9)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

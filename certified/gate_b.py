"""Exploratory scaling and exact certificate audit, no ML.

Online search never receives the offline oracle. Offline ablation is explicitly
separated from timings. Run from repository root.
"""
import argparse,csv,json,platform,statistics,subprocess,sys,random
from itertools import product
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns
from certified.exact import pool,simulate,bounds,search,search_precomputed,TICKS
from certified.scenarios import make

def write(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def ms(t):return (perf_counter_ns()-t)/1e6
def timed(fn):
    t=perf_counter_ns();x=fn();return x,ms(t)
def mean(v):return statistics.mean(v)
def median(v):return statistics.median(v)
def git(*args):
    try:return subprocess.check_output(["git",*args],text=True).strip()
    except Exception:return "unknown"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--quick",action="store_true")
    p.add_argument("--reps",type=int,default=2,help="independent demand realizations per graph size/topology")
    p.add_argument("--timing-reps",type=int,default=3)
    p.add_argument("--caps",type=int,nargs="+",default=[16,64,128])
    a=p.parse_args()
    caps=sorted(set(a.caps))
    if min(caps)<1 or a.reps<1 or a.timing_reps<1:p.error("positive caps and repetitions required")
    sizes=(6,24) if a.quick else (6,12,24,48,96)
    profiles=("nominal",) if a.quick else ("nominal","stress")
    intervals=(20,) if a.quick else (20,200)
    batches=(6,) if a.quick else (6,24)
    reps=1 if a.quick else a.reps
    a.out.mkdir(parents=True,exist_ok=True)
    context_rows=[];candidate_rows=[];ablation=[];timing=[]
    started=perf_counter_ns();first=True
    for rep,top,size,profile,interval,n in product(range(reps),("linear","branch","fork_join"),
                                                   sizes,profiles,intervals,batches):
        s=make(rep,top,size,profile,interval)
        seed=99000+rep*10000+size*10+("linear","branch","fork_join").index(top)
        ctx=dict(rep=rep,topology=top,functions=size,profile=profile,interval_ms=interval,batch=n)
        (ps,parts,attempts),generation_ms=timed(lambda:pool(s,max(caps),seed))
        assert ps and len(ps)==len({(x.groups,x.placement) for x in ps})
        # Common generation cost recorded once; method timing starts after plans exist.
        # Warm both methods once outside timing, on the first context.
        def exhaustive():return [simulate(s,x,n) for x in ps]
        def certified():return search(s,ps,n,3,0)
        if first:
            exhaustive();certified();first=False
        values=None;opt=None;expected=None
        # Deterministically randomize the execution order within each timing pair.
        rng=random.Random(seed+int(interval)+n+(1000 if profile=="stress" else 0))
        for trial in range(a.timing_reps):
            methods=["exhaustive","certified"];rng.shuffle(methods)
            results={}
            for position,method in enumerate(methods):
                result,elapsed=timed(exhaustive if method=="exhaustive" else certified)
                results[method]=result
                timing.append(dict(**ctx,pool=len(ps),trial=trial,position=position,method=method,
                    search_ms=elapsed,generation_ms=generation_ms,total_ms=elapsed+generation_ms,
                    evaluations=len(ps) if method=="exhaustive" else result[3]))
            actual=results["exhaustive"];q=results["certified"]
            if values is None:values=actual;opt=min(values);expected=q
            assert actual==values and q==expected
            assert q[1]==opt==q[2]
        all_bounds=[bounds(s,x,n) for x in ps]
        for i,(x,b,v) in enumerate(zip(ps,all_bounds,values)):
            assert 0<b[0]<=b[1]<=b[2]<=b[3]<=v,(ctx,i,b,v)
            candidate_rows.append(dict(**ctx,candidate=i,services=len(x.groups),
                groups=json.dumps(x.groups,separators=(",",":")),placement="/".join(map(str,x.placement)),
                actual_ticks=v,lb1_ticks=b[0],lb2_ticks=b[1],lb3_ticks=b[2],lb4_ticks=b[3],
                actual_ms=v/(n*TICKS)))
        context_rows.append(dict(**ctx,requested_pool=max(caps),actual_pool=len(ps),
                                 partitions=parts,perturbation_attempts=attempts,generation_ms=generation_ms,
                                 exact_evaluations=expected[3],optimum_ticks=opt))
        # Offline replay: same exact oracle, same nested prefix, no timing claims.
        # This isolates bound/ranking effects and eliminates duplicate budget labels.
        for cap in caps:
            m=min(cap,len(ps));optimum=min(values[:m])
            for level in range(4):
                lbs=[b[level] for b in all_bounds[:m]]
                for eps in (0,1,5,10):
                    budgets=sorted(set((1,min(3,m),min(5,m),max(1,(m+9)//10),m)))
                    for budget in budgets:
                        i,u,b,k=search_precomputed(lbs,lambda i:values[i],eps,budget)
                        assert b<=optimum<=u and 1<=k<=budget
                        # Exact regret certificate: compare by cross multiplication.
                        assert (u-optimum)*b<=(u-b)*optimum
                        if budget==m:assert 100*(u-b)<=eps*b
                        ablation.append(dict(**ctx,cap=cap,actual_pool=m,level=level+1,
                            epsilon_pct=eps,budget=budget,evaluated=k,incumbent_ticks=u,
                            lower_ticks=b,optimum_ticks=optimum,
                            regret_pct=100*(u-optimum)/optimum,gap_pct=100*(u-b)/b,
                            certified=100*(u-b)<=eps*b,saved_pct=100*(m-k)/m))
        print(f"{top} n={size} {profile} interval={interval} batch={n} rep={rep}: pool={len(ps)}, exact={expected[3]}",flush=True)
    write(a.out/"contexts.csv",context_rows);write(a.out/"candidates.csv",candidate_rows)
    write(a.out/"ablation.csv",ablation);write(a.out/"timing.csv",timing)
    # Aggregate within size/profile/cap; repeated contexts share graphs.
    ag=defaultdict(list)
    for r in ablation:
        if r["epsilon_pct"]==0 and r["budget"]==r["actual_pool"]:
            ag[r["functions"],r["profile"],r["cap"],r["level"]].append(r)
    summary=[]
    for (size,profile,cap,level),rr in sorted(ag.items()):
        summary.append(dict(functions=size,profile=profile,cap=cap,level=level,contexts=len(rr),
            mean_pool=mean([r["actual_pool"] for r in rr]),mean_evaluated=mean([r["evaluated"] for r in rr]),
            mean_saved_pct=mean([r["saved_pct"] for r in rr]),max_regret_pct=max(r["regret_pct"] for r in rr)))
    write(a.out/"summary.csv",summary)
    pairs=defaultdict(dict)
    keys=("rep","topology","functions","profile","interval_ms","batch","trial")
    for r in timing:pairs[tuple(r[k] for k in keys)][r["method"]]=r
    # Use median paired trial speedup per context, not independent timing replicates.
    speed=defaultdict(list)
    for key,rr in pairs.items():speed[key[:-1]].append(rr["exhaustive"]["total_ms"]/rr["certified"]["total_ms"])
    speed_rows=[dict(**dict(zip(keys[:-1],key)),median_total_speedup=median(v)) for key,v in speed.items()]
    write(a.out/"speedup.csv",speed_rows)
    report=dict(purpose="gate_b_exploratory_not_confirmatory",commit=git("rev-parse","HEAD"),
        git_status=git("status","--porcelain"),python=sys.version,host=platform.platform(),
        processor=platform.processor(),arguments={**vars(a),"out":str(a.out)},ticks_per_ms=TICKS,
        contexts=len(context_rows),candidates_checked=len(candidate_rows),
        actual_pool_min=min(r["actual_pool"] for r in context_rows),
        actual_pool_max=max(r["actual_pool"] for r in context_rows),
        ablation_rows=len(ablation),timing_rows=len(timing),bound_violations=0,certificate_violations=0,
        median_total_speedup=median([r["median_total_speedup"] for r in speed_rows]),
        summary=summary,wall_seconds=ms(started)/1000)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

"""V3 gate A: bound validity/tightness and deterministic certified search.

Offline oracle is ONLY for evaluation; search receives lazy evaluator.
No learner, no final scientific claims. Run from repository root.
"""
import argparse,csv,json,math,statistics,subprocess,time
from pathlib import Path
from study.model import make_scenario,prepare,evaluate,NETWORKS,INTERVALS
from certified.bounds import lower_bounds,certificate

def pool(s):
    unique={}; total=0; infeasible=0
    for fusion,t in [("none",.25),("pairs",.25)]+[("traffic",x) for x in (.05,.1,.25,.5,1.)]:
        for policy in ("cloud","edge","latency","fog_fixed"):
            total+=1
            p=prepare(s,fusion,policy,t)
            if p is None: infeasible+=1;continue
            groups,_,_,_,_,_,placement,_=p
            key=(tuple(groups),tuple(placement[u] for u in range(len(groups))))
            if key in unique: continue
            name=f"{fusion}+{policy}@{t}"
            unique[key]=dict(name=name,fusion=fusion,policy=policy,threshold=t,
                             **lower_bounds(s,p))
    return list(unique.values()),total,infeasible

def search(rows, evaluate_one, rank, budget, epsilon):
    remaining={r["name"]:r for r in rows}; upper=math.inf; chosen=None
    evaluated=pruned=0
    # No precomputed oracle costs are used in ranking or pruning.
    order=sorted(rows,key=lambda r:(r[rank],r["name"]))
    trace=[]
    for row in order:
        if row["name"] not in remaining:continue
        if evaluated>=budget:break
        value=evaluate_one(row)
        evaluated+=1
        del remaining[row["name"]]
        if value<upper:upper=value;chosen=row["name"]
        for name,r in list(remaining.items()):
            if r["lb"]>=upper:
                del remaining[name];pruned+=1
        gap=certificate(upper,(r["lb"] for r in remaining.values()))
        trace.append(gap)
        if gap<=epsilon:break
    return dict(chosen=chosen,upper=upper,gap=trace[-1],evaluated=evaluated,
                pruned=pruned,remaining=len(remaining))

def write(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def mean(xs):return statistics.mean(xs)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--groups",type=int,default=81)
    p.add_argument("--start",type=int,default=1620)
    a=p.parse_args()
    if a.groups<3 or a.start<1620:p.error("groups >=3, start >=1620")
    a.out.mkdir(parents=True,exist_ok=True)
    bounds=[]; results=[]; start=time.perf_counter()
    for g in range(a.start,a.start+a.groups):
        for net in NETWORKS:
            for interval in INTERVALS:
                for profile in ("nominal","stress"):
                    s=make_scenario(g,net,interval,profile)
                    rows,raw,infeasible=pool(s)
                    ctx=dict(group=g,topology=s.topology,profile=profile,
                             network=net,interval_ms=interval)
                    def simulate(r):
                        v=evaluate(s,r["fusion"],r["policy"],r["threshold"])
                        if not v["feasible"]:raise AssertionError("infeasible plan")
                        return v["mean_ms"]
                    oracle={}
                    for r in rows:
                        v=simulate(r); oracle[r["name"]]=v
                        tol=1e-8*max(1.,v)
                        assert r["cp"]<=r["workload"]+tol<=r["ordered"]+2*tol<=r["offset"]+3*tol,(ctx,r)
                        assert r["offset"]<=v+tol,(ctx,r,v)
                        bounds.append(dict(**ctx,**r,actual_ms=v,
                            cp_ratio=r["cp"]/v,workload_ratio=r["workload"]/v,
                            ordered_ratio=r["ordered"]/v,offset_ratio=r["offset"]/v))
                    optimum=min(oracle.values())
                    for rank in ("lb","heuristic"):
                        for eps in (0.,1.,5.,10.):
                            for budget in (1,3,5,len(rows)):
                                q=search(rows,simulate,rank,budget,eps)
                                regret=100*(q["upper"]/optimum-1)
                                assert regret<=q["gap"]+1e-6,(ctx,q,regret)
                                assert q["evaluated"]+q["pruned"]+q["remaining"]==len(rows)
                                assert q["evaluated"]<=budget
                                results.append(dict(**ctx,rank=rank,epsilon=eps,budget=budget,
                                    raw_candidates=raw,unique_candidates=len(rows),infeasible=infeasible,
                                    **q,optimum_ms=optimum,regret_pct=regret,
                                    saved_pct=100*(1-q["evaluated"]/len(rows)),
                                    certified=q["gap"]<=eps))
    write(a.out/"bounds.csv",bounds);write(a.out/"search.csv",results)
    summary=[]
    for profile in ("nominal","stress"):
        for rank in ("lb","heuristic"):
            for eps in (0.,1.,5.,10.):
                # Unlimited evaluation budget: compare certified stopping rates.
                r=[v for v in results if v["profile"]==profile and v["rank"]==rank
                   and v["epsilon"]==eps and v["budget"]==v["unique_candidates"]]
                # fixed budgets may coincide with full budget; duplicate identical rows
                # are removed for this aggregate.
                r=list({(v["group"],v["network"],v["interval_ms"]):v for v in r}.values())
                summary.append(dict(profile=profile,rank=rank,epsilon=eps,scenarios=len(r),
                    mean_candidates=mean([v["unique_candidates"] for v in r]),
                    mean_evaluated=mean([v["evaluated"] for v in r]),
                    mean_saved_pct=mean([v["saved_pct"] for v in r]),
                    mean_regret_pct=mean([v["regret_pct"] for v in r]),
                    max_regret_pct=max(v["regret_pct"] for v in r),
                    mean_gap_pct=mean([v["gap"] for v in r]),
                    certification_rate=mean([v["certified"] for v in r])))
    write(a.out/"summary.csv",summary)
    report=dict(purpose="exploratory_gate_a_not_confirmatory",
        commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        groups=a.groups,start=a.start,scenarios=a.groups*12,candidates_checked=len(bounds),
        search_runs=len(results),bound_violations=0,certificate_violations=0,
        mean_bound_ratios={k:mean([v[k+"_ratio"] for v in bounds])
                          for k in ("cp","workload","ordered","offset")},
        summary=summary,wall_seconds=time.perf_counter()-start)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

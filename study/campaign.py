"""Paired factorial campaigns E01 and E02."""
import argparse
from pathlib import Path
from statistics import mean
from collections import defaultdict
import numpy as np
from study.model import *
from study.io import write_csv, manifest, plot_summary

def main(experiment):
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--threshold",type=float,default=.25)
    p.add_argument("--profile",choices=("nominal","stress"),default="nominal")
    p.add_argument("--groups",type=int,default=81)
    a=p.parse_args()
    if a.groups<3 or a.groups%3 or a.threshold<0: p.error("groups multiple of 3, threshold >= 0")
    rows=[]
    for g in range(a.groups):
        for network in NETWORKS:
            for interval in INTERVALS:
                s=make_scenario(g,network,interval,a.profile)
                for f in FUSIONS:
                    for policy in (("fog_fixed","latency") if experiment=="e01" else POLICIES):
                        r=evaluate(s,f,policy,a.threshold)
                        rows.append(dict(group=g,topology=s.topology,n=s.n,network=network,
                            interval_ms=interval,profile=a.profile,fusion=f,policy=policy,
                            threshold_mb=a.threshold,**r))
    manifest(a.out,a);write_csv(a.out/"results.csv",rows)
    key="fusion" if experiment=="e01" else "policy"
    by=defaultdict(list)
    for r in rows: by[(r["topology"],r["network"],r["interval_ms"],r["fusion"],r["policy"])].append(r)
    summary=[]
    for (t,n,i,f,p),rs in sorted(by.items()):
        ok=[r for r in rs if r["feasible"]]
        summary.append(dict(topology=t,network=n,interval_ms=i,fusion=f,policy=p,
            scenarios=len(rs),infeasible=len(rs)-len(ok),
            mean_ms=mean(r["mean_ms"] for r in ok) if ok else None,
            p95_ms_mean=mean(r["p95_ms"] for r in ok) if ok else None,
            traffic_mb_hop=mean(r["traffic_mb_hop"] for r in ok) if ok else None))
    write_csv(a.out/"summary.csv",summary)
    # Paired contrasts within each graph and context, then cluster bootstrap.
    contrasts=[]
    by_case=defaultdict(dict)
    for r in rows:
        by_case[(r["group"],r["topology"],r["network"],r["interval_ms"])][(r["fusion"],r["policy"])]=r
    for top in ("all",)+TOPOLOGIES:
        comparisons=([(f,p,"none",p) for f in FUSIONS if f!="none"
                      for p in ("fog_fixed","latency")] if experiment=="e01"
                     else [(f,p,f,"cloud") for f in FUSIONS for p in POLICIES if p!="cloud"])
        for f,p,bf,bp in comparisons:
            differences=defaultdict(list); skipped=0
            for (g,t,net,interval),case in by_case.items():
                if top!="all" and top!=t: continue
                r,b=case[(f,p)],case[(bf,bp)]
                if not r["feasible"] or not b["feasible"]: skipped+=1;continue
                differences[g].append(100*(r["mean_ms"]-b["mean_ms"])/b["mean_ms"])
            vals=np.array([mean(v) for v in differences.values()])
            if len(vals):
                draws=np.random.default_rng(2027).choice(vals,(2000,len(vals)),replace=True).mean(axis=1)
                lo,hi=np.quantile(draws,[.025,.975])
                contrasts.append(dict(topology=top,fusion=f,policy=p,baseline_fusion=bf,
                    baseline_policy=bp,n_groups=len(vals),skipped_pairs=skipped,
                    mean_relative_delta_pct=float(vals.mean()),ci95_low=float(lo),ci95_high=float(hi)))
    write_csv(a.out/"paired_ci.csv",contrasts)
    plot_summary(rows,key,"mean_ms",a.out/"latency.png")
    plot_summary(rows,key,"traffic_mb_hop",a.out/"traffic.png")
    print(f"{experiment}: {len(rows)} candidate evaluations; {a.groups} graph groups")

if __name__=="__main__":
    raise SystemExit("Use experiments.E01_fusion.study or experiments.E02_placement.study")

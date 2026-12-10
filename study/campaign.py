"""Paired factorial campaigns E01 and E02."""
import argparse
from pathlib import Path
from statistics import mean
from collections import defaultdict
from study.model import *
from study.io import write_csv, manifest, plot_summary

def main(experiment):
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--threshold",type=float,default=.25)
    p.add_argument("--profile",choices=("nominal","stress"),default="nominal")
    p.add_argument("--groups",type=int,default=27)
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
    plot_summary(rows,key,"mean_ms",a.out/"latency.png")
    plot_summary(rows,key,"traffic_mb_hop",a.out/"traffic.png")
    print(f"{experiment}: {len(rows)} candidate evaluations; {a.groups} graph groups")

if __name__=="__main__":
    raise SystemExit("Use experiments.E01_fusion.study or experiments.E02_placement.study")

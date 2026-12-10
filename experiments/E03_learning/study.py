"""Grouped model selection, untouched test groups and shifted-infrastructure evaluation."""
import argparse
from pathlib import Path
from collections import defaultdict
from statistics import mean
from time import perf_counter_ns
import random
import math
import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from study.model import *
from study.io import write_csv, manifest, plot_summary

LEARNERS=("tree","forest","regression")
SEED=2027

def build(group_ids,profile):
    rows=[]
    for g in group_ids:
        for net in NETWORKS:
            for interval in INTERVALS:
                s=make_scenario(g,net,interval,profile)
                c=candidates(s)
                # All candidates are feasible by construction of this pilot.
                # Do not silently filter observations if future profiles change this.
                if any(not r["feasible"] for r in c.values()):
                    raise ValueError("Unexpected infeasibility: extend feasibility-aware protocol")
                cost=[c[k]["mean_ms"] for k in CANDIDATES]
                best=min(range(len(cost)),key=lambda i:(cost[i],CANDIDATES[i]))
                rows.append(dict(s=s,x=features(s),cost=cost,best=best,
                    p95=[c[k]["p95_ms"] for k in CANDIDATES],
                    traffic=[c[k]["traffic_mb_hop"] for k in CANDIDATES],
                    heuristic=CANDIDATES.index(deterministic_choice(s))))
    return rows

def arrays(rows):
    return (np.array([r["x"] for r in rows]),np.array([r["best"] for r in rows]),
            np.array([r["cost"] for r in rows]),np.array([r["s"].group for r in rows]))

def fit(method,depth,X,y,cost):
    if method=="tree":
        m=DecisionTreeClassifier(max_depth=depth,random_state=SEED)
    elif method=="forest":
        m=RandomForestClassifier(n_estimators=64,max_depth=depth,random_state=SEED,n_jobs=1)
    else:
        m=RandomForestRegressor(n_estimators=64,max_depth=depth,random_state=SEED,n_jobs=1)
    # Log latency preserves ordering and reduces scale dominance in regression.
    return m.fit(X,np.log(cost) if method=="regression" else y)

def predict(method,model,X):
    pred=model.predict(X)
    return np.argmin(pred,axis=1) if method=="regression" else pred.astype(int)

def regret(cost,pred):
    return 100*(cost[np.arange(len(pred)),pred]-cost.min(axis=1))/cost.min(axis=1)

def choose_fixed(cost):
    return int(np.argmin(((cost/cost.min(axis=1)[:,None])-1).mean(axis=0)))

def group_ci(rows,ref,seed=SEED):
    # Paired bootstrap on independent application groups, not request rows.
    diffs=defaultdict(list)
    for r in rows:
        key=(r["group"],r["network"],r["interval_ms"])
        diffs[r["group"]].append(r["regret_pct"]-ref[key])
    values=np.array([mean(v) for v in diffs.values()])
    rng=np.random.default_rng(seed)
    draws=rng.choice(values,size=(2000,len(values)),replace=True).mean(axis=1)
    return float(values.mean()),float(np.quantile(draws,.025)),float(np.quantile(draws,.975))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--groups",type=int,default=162)
    p.add_argument("--depths",type=int,nargs="+",default=[4,8])
    p.add_argument("--timing",action="store_true",help="Same-host decision-cost microbenchmark, nondeterministic")
    a=p.parse_args()
    if a.groups<18 or a.groups%9 or min(a.depths)<1: p.error("groups >= 18, multiple of 9; positive depths")
    groups=list(range(810,810+a.groups)); rng=random.Random(SEED)
    dev=[]; test=[]
    # Hold out independent graphs, stratified by topology, before generating costs.
    for top in TOPOLOGIES:
        gs=[g for g in groups if TOPOLOGIES[g%3]==top];rng.shuffle(gs)
        n=len(gs)//3;test+=gs[:n];dev+=gs[n:]
    assert not set(dev)&set(test)
    train=build(sorted(dev),"nominal")
    nominal=build(sorted(test),"nominal")
    stress=build(sorted(test),"stress")
    X,y,cost,G=arrays(train)
    folds=list(GroupKFold(n_splits=3).split(X,y,G))
    validation=[]; selected={}; models={}; fit_times=[]
    for method in LEARNERS:
        scores=[]
        for depth in sorted(set(a.depths)):
            vals=[]
            for fold,(tr,va) in enumerate(folds):
                assert not set(G[tr])&set(G[va])
                model=fit(method,depth,X[tr],y[tr],cost[tr])
                pred=predict(method,model,X[va])
                acc=float(np.mean(pred==y[va])); reg=float(np.mean(regret(cost[va],pred)))
                validation.append(dict(method=method,depth=depth,fold=fold,
                    train_groups=len(set(G[tr])),validation_groups=len(set(G[va])),
                    accuracy=acc,regret_pct=reg))
                vals.append((acc,reg))
            # Classifiers use accuracy; the regressor uses actual validation regret.
            # Test results never select hyperparameters.
            score=-mean(v[0] for v in vals) if method!="regression" else mean(v[1] for v in vals)
            scores.append((score,depth))
        depth=min(scores)[1];selected[method]=depth
        start=perf_counter_ns()
        models[method]=fit(method,depth,X,y,cost)
        fit_times.append(dict(method=method,depth=depth,train_ms=(perf_counter_ns()-start)/1e6))
    fixed=choose_fixed(cost)
    rows=[]; summaries=[]; dataset=[]; split_rows=[]; paired=[]; timings=[]
    for split,subset in (("development",train),("test_nominal",nominal),("test_stress",stress)):
        for r in subset:
            s=r["s"]
            dataset.append(dict(split=split,group=s.group,topology=s.topology,
                **dict(zip(FEATURES,r["x"])),best=CANDIDATES[r["best"]],
                **{k:v for k,v in zip(CANDIDATES,r["cost"])}))
    for fold,(tr,va) in enumerate(folds):
        split_rows.extend(dict(fold=fold,group=int(g),partition="train") for g in sorted(set(G[tr])))
        split_rows.extend(dict(fold=fold,group=int(g),partition="validation") for g in sorted(set(G[va])))
        split_rows.extend(dict(fold=fold,group=g,partition="test") for g in sorted(test))
    for split,subset in (("test_nominal",nominal),("test_stress",stress)):
        tx,ty,tc,tg=arrays(subset)
        predictions={m:predict(m,models[m],tx) for m in LEARNERS}
        predictions.update(fixed=np.full(len(subset),fixed),
                           deterministic=np.array([r["heuristic"] for r in subset]),
                           oracle=ty)
        by={}
        for method,pred in predictions.items():
            reg=regret(tc,pred); rs=[]
            for i,r in enumerate(subset):
                s=r["s"];k=int(pred[i])
                rs.append(dict(split=split,group=s.group,topology=s.topology,
                    network=s.network,interval_ms=s.interval,method=method,
                    prediction=CANDIDATES[k],best=CANDIDATES[r["best"]],
                    latency_ms=r["cost"][k],best_ms=r["cost"][r["best"]],
                    p95_ms=r["p95"][k],traffic_mb_hop=r["traffic"][k],
                    regret_pct=float(reg[i]),feasible=True))
            rows.extend(rs);by[method]=rs
            summaries.append(dict(split=split,method=method,
                depth=selected.get(method,""),accuracy=float(np.mean(pred==ty)),
                regret_pct=float(np.mean(reg)),p95_regret_pct=float(np.quantile(reg,.95)),
                max_regret_pct=float(np.max(reg)),mean_latency_ms=mean(r["latency_ms"] for r in rs),
                mean_traffic_mb_hop=mean(r["traffic_mb_hop"] for r in rs),
                n_groups=len(set(tg)),n_scenarios=len(rs),infeasible=0))
        for baseline in ("fixed","deterministic"):
            ref={(r["group"],r["network"],r["interval_ms"]):r["regret_pct"] for r in by[baseline]}
            for method in LEARNERS:
                delta,lo,hi=group_ci(by[method],ref)
                paired.append(dict(split=split,method=method,baseline=baseline,
                    delta_regret_pp=delta,ci95_low=lo,ci95_high=hi,n_groups=len(set(tg))))
        if a.timing:
            # Same fixed sample, three passes; no claims across different hosts.
            for r in subset[::max(1,len(subset)//12)][:12]:
                s=r["s"]
                def oracle():
                    c=candidates(s)
                    return min(CANDIDATES,key=lambda k:(c[k]["mean_ms"],k))
                funcs={m:(lambda m=m:predict(m,models[m],np.array([features(s)])))
                       for m in LEARNERS}
                funcs.update(fixed=lambda:fixed,deterministic=lambda:deterministic_choice(s),oracle=oracle)
                for method,fn in funcs.items():
                    fn() # warm-up
                    for rep in range(3):
                        start=perf_counter_ns();fn();elapsed=(perf_counter_ns()-start)/1e6
                        timings.append(dict(split=split,group=s.group,network=s.network,
                            interval_ms=s.interval,method=method,rep=rep,decision_ms=elapsed))
    manifest(a.out,a)
    for name,data in (("dataset",dataset),("splits",split_rows),("validation",validation),
                      ("predictions",rows),("summary",summaries),("paired_ci",paired)):
        write_csv(a.out/(name+".csv"),data)
    if a.timing:
        write_csv(a.out/"decision_cost.csv",timings)
        write_csv(a.out/"training_cost.csv",fit_times)
    (a.out/"tree_rules.txt").write_text(export_text(models["tree"],feature_names=list(FEATURES)),encoding="utf-8")
    for split in ("test_nominal","test_stress"):
        plot_summary([r for r in summaries if r["split"]==split],"method","regret_pct",a.out/(split+"_regret.png"))
    print("Selected depths (validation only):",selected,"fixed:",CANDIDATES[fixed])
    for r in summaries: print(r)
if __name__=="__main__": main()

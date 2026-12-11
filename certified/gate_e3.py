"""WGRS final exploratory algorithm gate: pre-search strategy selection.

No candidate simulation, measured decision time or oracle enters online features.
Both arms use the unchanged exact progressive search. Certificates are local
to the selected finite pool, not the union of both pools.
"""
import argparse,hashlib,json,math,platform,random,statistics,subprocess,sys
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import sklearn
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestRegressor
from certified import kios as k, exact as ref, joint as j
from certified.external import write_csv
from certified.gate_d1 import validate
from certified.gate_e import design

ARMS=("placement_only","joint")
METHODS=("always_placement","always_joint","heuristic","decision_tree","random_forest")
FEATURES=("functions","edges","legal_chain_fraction","legal_payload_fraction",
          "specialized_fraction","mean_eligible_devices","mean_pair_eligible_devices",
          "total_payload_mbit","sum_fastest_ms","sum_slowest_ms","memory_mbit",
          "storage_mbit","batch","interval_ms","interval_to_cloud_work")
THRESHOLDS=(0.,.1,.25,.5,1.01)
def git(*args):return subprocess.check_output(["git",*args],text=True).strip()

def features(w,config,n,delta):
    edges=w.edges
    indeg=[0]*w.n;outdeg=[0]*w.n
    for u,v,_ in edges:outdeg[u]+=1;indeg[v]+=1
    eligible=[k.eligibility(w,(u,),config) for u in range(w.n)]
    assert all(eligible)
    legal=[]
    for u,v,payload in edges:
        if outdeg[u]==1 and indeg[v]==1:
            dev=k.eligibility(w,(u,v),config)
            if dev:legal.append((payload,len(dev)))
    total=sum(d for _,_,d in edges)
    cloud=sum(x[5] for x in w.latency)
    x=(w.n,len(edges),len(legal)/max(1,len(edges)),
       float(sum(d for d,_ in legal)/total) if total else 0.,
       sum(c!=0 for c in w.capability)/w.n,
       sum(map(len,eligible))/w.n,
       sum(m for _,m in legal)/max(1,len(legal)),
       float(total),
       float(sum(min(w.latency[u][d] for d in ds) for u,ds in enumerate(eligible))),
       float(sum(max(w.latency[u][d] for d in ds) for u,ds in enumerate(eligible))),
       float(sum(w.memory)),float(sum(w.storage)),n,delta/ref.TICKS,
       float(k.F(delta,ref.TICKS)/cloud))
    assert len(x)==len(FEATURES) and np.isfinite(x).all()
    return x

def choose(method,w,c,n,d,models):
    if method=="always_placement":return 0,None,None
    if method=="always_joint":return 1,None,None
    x=features(w,c,n,d)
    if method=="heuristic":
        threshold=models["heuristic"]
        return int(x[2]>0 and x[2]>=threshold),None,None
    if method=="decision_tree":
        return int(models[method].predict(np.asarray([x]))[0]),None,None
    if method=="random_forest":
        benefit,cost=models[method].predict(np.asarray([x]))[0]
        return int(benefit>cost),float(benefit),float(cost)
    raise ValueError(method)

def execute(spec,cap,method,models):
    w,c,n,d,seed,ctx=spec
    t0=perf_counter_ns()
    arm_index,pred_b,pred_c=choose(method,w,c,n,d,models)
    t1=perf_counter_ns()
    arm=ARMS[arm_index]
    plans=j.pool(w,c,"midpoint",cap,seed,arm)
    t2=perf_counter_ns()
    q,counts=k.search(plans,n,d,"progressive")
    t3=perf_counter_ns()
    assert q[1]==q[2] and 1<=q[3]<=len(plans)
    row=dict(**ctx,method=method,arm=arm,pool=len(plans),chosen=q[0],
             actual_ticks=q[1],lower_ticks=q[2],evaluated=q[3],lb4=counts[3],
             mean_latency_ms=q[1]/(n*ref.TICKS),
             selection_ms=(t1-t0)/1e6,generation_ms=(t2-t1)/1e6,
             search_ms=(t3-t2)/1e6,total_ms=(t3-t0)/1e6,
             predicted_relative_benefit=pred_b if pred_b is not None else "",
             predicted_relative_cost=pred_c if pred_c is not None else "")
    return plans,row

def oracle(spec,cap):
    w,c,n,d,seed,_=spec;out={}
    for arm in ARMS:
        plans=j.pool(w,c,"midpoint",cap,seed,arm)
        assert plans and len(plans)<=cap
        assert len(plans)==len({(p.groups,p.placement) for p in plans})
        values=[]
        for p in plans:
            assert all(dev in k.eligibility(w,g,c) for g,dev in zip(p.groups,p.placement))
            v=k.simulate(p,n,d);lb=k.Bound(p,n,d).value(4)
            assert 0<lb<=v
            values.append(v)
        out[arm]=(plans,values)
    return out

def audit(plans,row,truth):
    pp,values=truth[row["arm"]]
    assert pp==plans
    assert row["actual_ticks"]==row["lower_ticks"]==values[row["chosen"]]==min(values)

def label(spec,cap,reps,split):
    w,c,n,d,seed,ctx=spec
    truth=oracle(spec,cap)
    methods=METHODS[:2];rng=random.Random(seed+n+d+100)
    for method in methods:
        plans,row=execute(spec,cap,method,{})
        audit(plans,row,truth)
    raw=[]
    for trial in range(reps):
        order=list(methods);rng.shuffle(order)
        for pos,method in enumerate(order):
            plans,row=execute(spec,cap,method,{})
            audit(plans,row,truth)
            raw.append(dict(split=split,trial=trial,position=pos,**row))
    times=[statistics.median(r["total_ms"] for r in raw if r["arm"]==arm) for arm in ARMS]
    lat=[min(truth[arm][1])/(n*ref.TICKS) for arm in ARMS]
    # Explicit accounting objective J = mean modeled response ms + decision ms.
    # Not physical batch makespan or observed end-to-end deployment latency.
    benefit=(lat[0]-lat[1])/lat[0];cost=(times[1]-times[0])/lat[0]
    scores=[l+t for l,t in zip(lat,times)]
    x=features(w,c,n,d)
    row=dict(split=split,**ctx,placement_latency_ms=lat[0],joint_latency_ms=lat[1],
             placement_decision_ms=times[0],joint_decision_ms=times[1],
             relative_benefit=benefit,relative_cost=cost,
             preferred_arm=ARMS[int(scores[1]<scores[0])],
             **{"feature_"+f:v for f,v in zip(FEATURES,x)})
    return x,np.asarray([benefit,cost]),np.asarray(scores),row,raw

def fit(train,val,quick):
    x=np.asarray([v[0] for v in train]);y=np.asarray([v[1] for v in train])
    vx=np.asarray([v[0] for v in val]);vs=np.asarray([v[2] for v in val])
    records=[];models={}
    def loss(pred):
        selected=vs[np.arange(len(vs)),np.asarray(pred,dtype=int)]
        return float(np.mean((selected/np.min(vs,axis=1)-1)*100))
    choices=[]
    for threshold in THRESHOLDS:
        pred=(vx[:,2]>0)&(vx[:,2]>=threshold)
        value=loss(pred)
        choices.append((value,threshold))
        records.append(dict(method="heuristic",parameter=threshold,validation_regret_pct=value,fit_ms=0.,selected=False))
    _,threshold=min(choices);models["heuristic"]=threshold
    for row in records:row["selected"]=row["parameter"]==threshold
    for method,depths in (("decision_tree",(2,3)),("random_forest",(3,5))):
        candidates=[]
        for depth in depths:
            if method=="decision_tree":
                model=DecisionTreeClassifier(max_depth=depth,min_samples_leaf=3,random_state=2027)
                target=(y[:,0]>y[:,1]).astype(int)
            else:
                model=RandomForestRegressor(n_estimators=12 if quick else 24,max_depth=depth,
                              min_samples_leaf=3,n_jobs=1,random_state=2027)
                target=y
            t0=perf_counter_ns();model.fit(x,target);fit_ms=(perf_counter_ns()-t0)/1e6
            pred=model.predict(vx)
            if method=="random_forest":pred=pred[:,0]>pred[:,1]
            value=loss(pred)
            candidates.append((value,depth,model))
            records.append(dict(method=method,parameter=depth,validation_regret_pct=value,fit_ms=fit_ms,selected=False))
        _,depth,models[method]=min(candidates,key=lambda r:(r[0],r[1]))
        for row in records:
            if row["method"]==method:row["selected"]=row["parameter"]==depth
    return models,records

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,default=Path("study_outputs/external_sources/kios/SyntheticWorkflows.zip"))
    p.add_argument("--out",type=Path,required=True);p.add_argument("--quick",action="store_true")
    p.add_argument("--cap",type=int,default=128);p.add_argument("--timing-reps",type=int,default=3)
    a=p.parse_args()
    if min(a.cap,a.timing_reps)<1:p.error("positive cap/repetitions")
    if a.out.exists() and any(a.out.iterdir()):p.error("output must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    start=perf_counter_ns();head=git("rev-parse","HEAD");status=git("status","--porcelain")
    ws=k.load(a.archive);checked=validate(ws)
    cap=min(a.cap,32) if a.quick else a.cap
    split={s:[w for w in ws if int(w.name.split("_")[1]) in ids]
           for s,ids in (("train",(1,) if a.quick else (1,2,3)),("validation",(4,)),("test",(5,)))}
    assert all(split.values())
    assert len({w.name for part in split.values() for w in part})==sum(map(len,split.values()))
    train=[];val=[];labels=[];label_timing=[]
    for name,target in (("train",train),("validation",val)):
        for spec in design(split[name],a.quick,("C1",)):
            item=label(spec,cap,a.timing_reps,name);target.append(item)
            labels.append(item[3]);label_timing.extend(item[4])
            print(name,spec[-1],flush=True)
    models,validation=fit(train,val,a.quick)
    write_csv(a.out/"development_labels.csv",labels)
    write_csv(a.out/"development_timing.csv",label_timing)
    write_csv(a.out/"validation.csv",validation)
    test=[];contexts=[];paired=[];audit_candidates=0
    for spec in design(split["test"],a.quick,("C1",) if a.quick else ("C1","C2")):
        w,c,n,d,seed,ctx=spec
        truth=oracle(spec,cap);x=features(w,c,n,d)
        best=[min(truth[arm][1]) for arm in ARMS];union=min(best)
        audit_candidates+=sum(len(truth[arm][0]) for arm in ARMS)
        contexts.append(dict(**ctx,placement_optimum_ticks=best[0],joint_optimum_ticks=best[1],
            union_optimum_ticks=union,placement_pool=len(truth[ARMS[0]][0]),joint_pool=len(truth[ARMS[1]][0]),
            placement_pool_sha256=hashlib.sha256(repr(truth[ARMS[0]][0]).encode()).hexdigest(),
            joint_pool_sha256=hashlib.sha256(repr(truth[ARMS[1]][0]).encode()).hexdigest(),
            **{"feature_"+f:v for f,v in zip(FEATURES,x)}))
        rng=random.Random(seed+n+d+900)
        order=list(METHODS);rng.shuffle(order)
        for method in order:
            plans,row=execute(spec,cap,method,models);audit(plans,row,truth)
        signature={}
        for trial in range(a.timing_reps):
            order=list(METHODS);rng.shuffle(order);rows={}
            for pos,method in enumerate(order):
                plans,row=execute(spec,cap,method,models);audit(plans,row,truth)
                sig=tuple(row[f] for f in ("arm","pool","chosen","actual_ticks","lower_ticks","evaluated"))
                if method in signature:assert sig==signature[method]
                else:signature[method]=sig
                row.update(trial=trial,position=pos,union_optimum_ticks=union,
                           union_regret_pct=100*(row["actual_ticks"]-union)/union,
                           accounting_h1_ms=row["mean_latency_ms"]+row["total_ms"],
                           accounting_hbatch_ms=row["mean_latency_ms"]+row["total_ms"]/n)
                test.append(row);rows[method]=row
            # Counterfactual reference using separately timed fixed policies.
            # Noise can make a selector's measured score slightly lower than
            # this reference. This is NOT a certified objective or regret bound.
            baseline=min(rows[m]["accounting_h1_ms"] for m in METHODS[:2])
            baseline_hbatch=min(rows[m]["accounting_hbatch_ms"] for m in METHODS[:2])
            for method,row in rows.items():
                paired.append(dict(**ctx,trial=trial,method=method,arm=row["arm"],
                    measured_reference_h1_ms=baseline,
                    excess_vs_reference_h1_pct=100*(row["accounting_h1_ms"]/baseline-1),
                    measured_reference_hbatch_ms=baseline_hbatch,
                    excess_vs_reference_hbatch_pct=100*(row["accounting_hbatch_ms"]/baseline_hbatch-1),
                    ratio_vs_placement_total= row["total_ms"]/rows["always_placement"]["total_ms"],
                    ratio_vs_joint_total=row["total_ms"]/rows["always_joint"]["total_ms"]))
        print("test",ctx,flush=True)
    write_csv(a.out/"test_contexts.csv",contexts)
    write_csv(a.out/"test_timing.csv",test)
    write_csv(a.out/"test_paired.csv",paired)
    keys=("workflow","functions","config","network","interval_ratio","interval_ticks","batch","method")
    by=defaultdict(list)
    for row in test:by[tuple(row[f] for f in keys)].append(row)
    per=[]
    for key,rows in by.items():
        assert len(rows)==a.timing_reps
        row=dict(zip(keys,key));row["arm"]=rows[0]["arm"]
        for f in ("pool","evaluated","mean_latency_ms","union_regret_pct","selection_ms","generation_ms",
                  "search_ms","total_ms","accounting_h1_ms","accounting_hbatch_ms"):
            row[f]=statistics.median(r[f] for r in rows)
        per.append(row)
    write_csv(a.out/"per_context.csv",per)
    summary=[]
    for config in ("all",)+tuple(sorted({r["config"] for r in per})):
        for method in METHODS:
            rows=[r for r in per if r["method"]==method and (config=="all" or r["config"]==config)]
            summary.append(dict(config=config,method=method,contexts=len(rows),
                joint_count=sum(r["arm"]=="joint" for r in rows),
                union_optimum_count=sum(r["union_regret_pct"]==0 for r in rows),
                mean_union_regret_pct=statistics.mean(r["union_regret_pct"] for r in rows),
                max_union_regret_pct=max(r["union_regret_pct"] for r in rows),
                median_selection_ms=statistics.median(r["selection_ms"] for r in rows),
                median_total_ms=statistics.median(r["total_ms"] for r in rows)))
    write_csv(a.out/"summary.csv",summary)
    assert git("rev-parse","HEAD")==head and git("status","--porcelain")==status
    report=dict(purpose="WGRS_exploratory_presearch_selector",commit=head,git_status=status,
        python=sys.version,numpy=np.__version__,sklearn=sklearn.__version__,host=platform.platform(),
        processor=platform.processor(),quick=a.quick,cap=cap,timing_reps=a.timing_reps,
        source_sha256=k.SHA256,validation_candidates=checked,
        split={name:[w.name for w in graphs] for name,graphs in split.items()},
        train_contexts=len(train),validation_contexts=len(val),test_contexts=len(contexts),
        test_pool_candidates_audited=audit_candidates,test_timing_rows=len(test),
        bound_violations=0,certificate_violations=0,validation=validation,summary=summary,
        wall_seconds=(perf_counter_ns()-start)/1e9)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

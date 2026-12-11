"""WGRS exploratory E1 (joint optimization) and E2 (budget/ML), KIOS only."""
import argparse,hashlib,json,math,platform,random,statistics,subprocess,sys
from pathlib import Path
from time import perf_counter_ns
from collections import defaultdict
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor
from certified import kios as k,exact as ref,joint as j,anytime_kios as ak
from certified.external import write_csv
from certified.gate_d1 import validate

def git(*args):return subprocess.check_output(["git",*args],text=True).strip()
def design(ws,quick,configs):
    for w in ws:
        for config in configs:
            for ratio in (k.F(".1"),) if quick else (k.F(".1"),k.F("1")):
                delta=ref.ticks(sum(x[5] for x in w.latency)*ratio)
                for n in (6,) if quick else (6,24):
                    seed=280000+int(w.name.replace("_",""))*10+int(config[1])
                    ctx=dict(workflow=w.name,functions=w.n,config=config,network="midpoint",
                        interval_ratio=float(ratio),interval_ticks=delta,batch=n)
                    yield w,config,n,delta,seed,ctx

def e1(ws,a,cap):
    candidates=[];timings=[];pairs=[];contexts=[]
    for w,c,n,d,seed,ctx in design(ws,a.quick,("C1",)):
        pools={arm:j.pool(w,c,"midpoint",cap,seed,arm) for arm in j.ARMS}
        vals={}
        for arm,plans in pools.items():
            assert len(plans)<=cap and len(plans)==len({(p.groups,p.placement) for p in plans})
            vals[arm]=[k.simulate(p,n,d) for p in plans]
            for i,(p,v) in enumerate(zip(plans,vals[arm])):
                b=k.Bound(p,n,d).value(4);assert 0<b<=v
                candidates.append(dict(**ctx,arm=arm,candidate=i,services=len(p.groups),
                    groups=json.dumps(p.groups),placement="/".join(map(str,p.placement)),actual_ticks=v,lb4_ticks=b))
        baseline=pools["fixed"][0]
        assert baseline in pools["group_fixed"] and baseline in pools["placement_only"] and baseline in pools["joint"]
        assert all(j.task_placement(p)==j.task_placement(baseline) for p in pools["group_fixed"])
        assert all(len(p.groups)==w.n for p in pools["placement_only"])
        # Matched assignment counterfactuals for each grouped joint candidate.
        # A separate offline audit, not counted in online optimization time.
        cache={}
        for i,p in enumerate(pools["joint"]):
            if len(p.groups)==w.n:continue
            expanded=j.expand(w,p,c,"midpoint")
            assert j.task_placement(p)==j.task_placement(expanded)
            if expanded not in cache:cache[expanded]=k.simulate(expanded,n,d)
            pairs.append(dict(**ctx,candidate=i,services=len(p.groups),grouped_ticks=vals["joint"][i],
                        same_placement_ungrouped_ticks=cache[expanded]))
        best={arm:min(v) for arm,v in vals.items()}
        contexts.append(dict(**ctx,**{arm+"_pool":len(pools[arm]) for arm in j.ARMS},
            **{arm+"_best_ticks":best[arm] for arm in j.ARMS},
            union_best_ticks=min(best.values()),matched_grouped_candidates=len([p for p in pools["joint"] if len(p.groups)<w.n])))
        def run(arm):
            t0=perf_counter_ns();plans=j.pool(w,c,"midpoint",cap,seed,arm);t1=perf_counter_ns()
            if arm=="fixed":
                v=k.simulate(plans[0],n,d);q=(0,v,v,1)
            else:q,_=k.search(plans,n,d,"progressive")
            t2=perf_counter_ns()
            assert plans==pools[arm] and q[1]==q[2]==best[arm] and vals[arm][q[0]]==q[1]
            return q,(t1-t0)/1e6,(t2-t1)/1e6,(t2-t0)/1e6
        rng=random.Random(seed+d+n);arms=list(j.ARMS);rng.shuffle(arms)
        for arm in arms:run(arm)
        for trial in range(a.timing_reps):
            arms=list(j.ARMS);rng.shuffle(arms)
            for position,arm in enumerate(arms):
                q,g,s,t=run(arm)
                timings.append(dict(**ctx,arm=arm,trial=trial,position=position,pool=len(pools[arm]),
                    chosen=q[0],actual_ticks=q[1],evaluated=q[3],generation_ms=g,decision_ms=s,total_ms=t))
        print("E1",w.name,c,n,d,flush=True)
    for name,rows in (("e1_candidates",candidates),("e1_timing",timings),("e1_contexts",contexts),("e1_matched",pairs)):
        if rows:write_csv(a.out/(name+".csv"),rows)
    return dict(contexts=len(contexts),candidates=len(candidates),matched_pairs=len(pairs),timing_rows=len(timings))

def dataset(spec,cap,split):
    w,c,n,d,seed,ctx=spec
    plans=k.pool(w,c,"midpoint",cap,seed)[0];xx=[];aa=[];yy=[];rows=[]
    for i,p in enumerate(plans):
        st=k.Bound(p,n,d);x,log_a=ak.features(w,p,n,d,st)
        v=k.simulate(p,n,d);lb=st.value(4);assert 0<lb<=v
        y=math.log(v/(n*ref.TICKS))
        xx.append(x);aa.append(log_a);yy.append(y)
        rows.append(dict(split=split,**ctx,candidate=i,actual_ticks=v,lb4_ticks=lb,
            groups=json.dumps(p.groups),placement="/".join(map(str,p.placement)),
            **{"feature_"+key:value for key,value in zip(ak.FEATURES,x)}))
    return plans,np.asarray(xx),np.asarray(aa),np.asarray(yy),rows

def fit(train,val,quick):
    x=np.concatenate([d[1] for d in train])
    y=np.concatenate([d[3]-d[2] for d in train]);choices=[];records=[]
    for depth in (6,12):
        model=RandomForestRegressor(n_estimators=12 if quick else 24,max_depth=depth,
                    min_samples_leaf=3,n_jobs=1,random_state=2027)
        start=perf_counter_ns();model.fit(x,y);cost=(perf_counter_ns()-start)/1e6
        regrets=[]
        for _,vx,va,vy,_ in val:
            i=int(np.argmin(model.predict(vx)+va))
            regrets.append(100*math.expm1(float(vy[i]-min(vy))))
        loss=float(np.mean(regrets))
        choices.append((loss,depth,model));records.append(dict(depth=depth,validation_top1_regret_pct=loss,fit_ms=cost))
    _,depth,model=min(choices,key=lambda v:(v[0],v[1]))
    for r in records:r["selected"]=r["depth"]==depth
    return model,records

def e2(ws,a,cap):
    # Graph-disjoint split by source instance suffix, stratified by size.
    # Quick uses 1,4,5; full uses 1-3,4,5. Previously explored KIOS corpus:
    # this is a development holdout, not independent confirmatory evidence.
    split={s:[w for w in ws if int(w.name.split("_")[1]) in ids]
           for s,ids in (("train",(1,) if a.quick else (1,2,3)),("validation",(4,)),("test",(5,)))}
    assert all(split.values())
    configs=("C1",) if a.quick else ("C1","C2")
    train=[];val=[];data=[]
    for name,target in (("train",train),("validation",val)):
        for spec in design(split[name],a.quick,configs):
            ds=dataset(spec,cap,name);target.append(ds);data.extend(ds[-1])
    model,validation=fit(train,val,a.quick)
    traces=[];outcomes=[];contexts=[]
    for spec in design(split["test"],a.quick,configs):
        w,c,n,d,seed,ctx=spec
        plans,x,aa,yy,rr=dataset(spec,cap,"test");data.extend(rr)
        values=[r["actual_ticks"] for r in rr];best=min(values);m=len(plans)
        contexts.append(dict(**ctx,pool=m,optimum_ticks=best,pool_sha256=hashlib.sha256(repr(plans).encode()).hexdigest()))
        rng=random.Random(seed+n+d);methods=list(ak.METHODS);rng.shuffle(methods)
        for method in methods:
            pp,tt,_=ak.run(w,c,"midpoint",cap,seed,n,d,method,model)
            assert pp==plans and tt[-1]["upper"]==tt[-1]["lower"]==best
        signatures={}
        for trial in range(a.timing_reps):
            methods=list(ak.METHODS);rng.shuffle(methods)
            for pos,method in enumerate(methods):
                pp,tt,gen=ak.run(w,c,"midpoint",cap,seed,n,d,method,model)
                assert pp==plans and tt[-1]["upper"]==tt[-1]["lower"]==best
                sig=[tuple(t[f] for f in ("event","chosen","upper","lower","evaluated","lb1","lb2","lb3","lb4")) for t in tt]
                if method in signatures:assert sig==signatures[method]
                else:signatures[method]=sig
                prev=None
                for step,t in enumerate(tt):
                    u,b=t["upper"],t["lower"]
                    assert 0<b<=best<=u==values[t["chosen"]]
                    assert (u-best)*b<=(u-b)*best
                    assert 1<=t["evaluated"]<=m
                    if prev:
                        assert prev["upper"]>=u and prev["lower"]<=b and prev["elapsed_ns"]<=t["elapsed_ns"] and prev["evaluated"]<=t["evaluated"]
                    prev=t
                    traces.append(dict(**ctx,method=method,trial=trial,position=pos,step=step,
                                       pool=m,generation_ns=gen,**t))
                def emit(kind,budget,eps,t):
                    row=dict(**ctx,method=method,trial=trial,pool=m,budget_kind=kind,budget=budget,
                            epsilon_pct=eps,optimum_ticks=best)
                    if t is None:row.update(decision=False,certified=False,evaluated=0,elapsed_ms="",
                                            incumbent_ticks="",lower_ticks="",regret_pct="",gap_pct="")
                    else:
                        u,b=t["upper"],t["lower"]
                        row.update(decision=True,certified=ak.enough(t,eps),evaluated=t["evaluated"],
                            elapsed_ms=t["elapsed_ns"]/1e6,incumbent_ticks=u,lower_ticks=b,
                            regret_pct=100*(u-best)/best,gap_pct=100*(u-b)/b)
                    outcomes.append(row)
                for eps in (0,5,10):
                    for budget in sorted({1,min(3,m),min(5,m),min(13,m),m}):
                        t=ak.at_count(tt,budget,eps);assert t["evaluated"]<=budget
                        emit("evaluations",budget,eps,t)
                    for ms in (10,25,50,100,250):
                        t=ak.at_time(tt,ms,eps)
                        assert t is None or t["elapsed_ns"]<=ms*1000000
                        emit("milliseconds",ms,eps,t)
        print("E2",w.name,c,n,d,flush=True)
    for name,rows in (("e2_dataset",data),("e2_validation",validation),("e2_contexts",contexts),
                      ("e2_traces",traces),("e2_outcomes",outcomes)):
        write_csv(a.out/(name+".csv"),rows)
    return dict(train_graphs=len(split["train"]),validation_graphs=len(split["validation"]),
        test_graphs=len(split["test"]),train_contexts=len(train),validation_contexts=len(val),
        test_contexts=len(contexts),dataset_rows=len(data),trace_rows=len(traces),outcome_rows=len(outcomes),
        validation=validation)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,default=Path("study_outputs/external_sources/kios/SyntheticWorkflows.zip"))
    p.add_argument("--out",type=Path,required=True);p.add_argument("--quick",action="store_true")
    p.add_argument("--stage",choices=("all","e1","e2"),default="all")
    p.add_argument("--cap",type=int,default=128);p.add_argument("--timing-reps",type=int,default=3)
    a=p.parse_args()
    if min(a.cap,a.timing_reps)<1:p.error("positive cap/repetitions")
    if a.out.exists() and any(a.out.iterdir()):p.error("output must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    head=git("rev-parse","HEAD");status=git("status","--porcelain");start=perf_counter_ns()
    ws=k.load(a.archive);checked=validate(ws)
    cap=min(a.cap,32) if a.quick else a.cap
    report=dict(purpose="WGRS_exploratory_joint_and_budget",commit=head,git_status=status,
        host=platform.platform(),processor=platform.processor(),python=sys.version,numpy=np.__version__,
        sklearn=sklearn.__version__,source_sha256=k.SHA256,quick=a.quick,cap=cap,timing_reps=a.timing_reps,
        validation_candidates=checked,stage=a.stage)
    if a.stage in ("all","e1"):
        report["e1"]=e1([w for w in ws if w.name.endswith("_1")] if a.quick else ws,a,cap)
    if a.stage in ("all","e2"):report["e2"]=e2(ws,a,cap)
    assert git("rev-parse","HEAD")==head and git("status","--porcelain")==status
    report.update(bound_violations=0,certificate_violations=0,wall_seconds=(perf_counter_ns()-start)/1e9)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

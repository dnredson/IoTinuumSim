"""Exploratory Gate C: disjoint graph groups, matched count/time budgets."""
import argparse,csv,hashlib,json,math,platform,random,statistics,subprocess,sys
from collections import defaultdict
from itertools import product
from pathlib import Path
from time import perf_counter_ns
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor
from certified import exact as ref,optimized as opt
from certified.scenarios import make
from certified.learning import FEATURES,METHODS,describe,run,at_count,at_time

def write(path,rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def git(*args):return subprocess.check_output(["git",*args],text=True).strip()
def context(rep,top,size,profile,interval,n):
    s=make(rep,top,size,profile,interval)
    seed=99000+rep*10000+size*10+("linear","branch","fork_join").index(top)
    return s,seed,dict(rep=rep,topology=top,functions=size,profile=profile,interval_ms=interval,batch=n)

def design(reps,sizes,profiles,quick):
    return product(reps,("linear","branch","fork_join"),sizes,profiles,
                   (20,) if quick else (20,200),(6,) if quick else (6,24))

def data_for(spec,cap,split):
    s,seed,ctx=context(*spec)
    plans,_,_=opt.pool(s,cap,seed)
    xx=[];aa=[];yy=[];rows=[]
    for i,p in enumerate(plans):
        st=opt.BoundState(s,p,ctx["batch"])
        x,a=describe(s,p,ctx["batch"],st)
        v=ref.simulate(s,p,ctx["batch"])
        lb=st.value(4)
        assert 0<lb<=v
        y=v/(ctx["batch"]*ref.TICKS)
        xx.append(x);aa.append(math.log(a));yy.append(math.log(y))
        rows.append(dict(split=split,**ctx,candidate=i,actual_ticks=v,lb4_ticks=lb,
            groups=json.dumps(p.groups,separators=(",",":")),
            placement="/".join(map(str,p.placement)),**{"feature_"+key:value for key,value in zip(FEATURES,x)}))
    return s,seed,ctx,plans,np.asarray(xx),np.asarray(aa),np.asarray(yy),rows

def fit(train,val,quick):
    x=np.concatenate([d[4] for d in train]);a=np.concatenate([d[5] for d in train])
    y=np.concatenate([d[6] for d in train])
    models={};results=[]
    for name in ("direct","residual"):
        target=y if name=="direct" else y-a
        choices=[]
        for depth in (8,16):
            model=RandomForestRegressor(n_estimators=16 if quick else 48,max_depth=depth,
                min_samples_leaf=3,random_state=2027,n_jobs=1)
            t=perf_counter_ns();model.fit(x,target);fit_ns=perf_counter_ns()-t
            losses=[]
            for d in val:
                scores=model.predict(d[4])+(d[5] if name=="residual" else 0.)
                order=np.argsort(scores,kind="stable")
                # Validation proxy: mean relative regret of first 1 and first 3 ranks.
                losses.append(np.expm1(d[6][order[0]]-min(d[6]))*100)
                losses.append(np.expm1(min(d[6][order[:3]])-min(d[6]))*100)
            loss=float(np.mean(losses))
            results.append(dict(model=name,depth=depth,validation_regret_pct=loss,
                                fit_ms=fit_ns/1e6,selected=False))
            choices.append((loss,depth,model))
        _,depth,models[name]=min(choices,key=lambda z:(z[0],z[1]))
        for r in results:
            if r["model"]==name and r["depth"]==depth:r["selected"]=True
    return models,results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--quick",action="store_true")
    p.add_argument("--timing-reps",type=int,default=3)
    p.add_argument("--cap",type=int,default=128)
    a=p.parse_args()
    if min(a.cap,a.timing_reps)<1:p.error("positive cap and timing repetitions required")
    if a.out.exists() and any(a.out.iterdir()):p.error("output directory must be empty")
    a.out.mkdir(parents=True,exist_ok=True)
    head=git("rev-parse","HEAD");status=git("status","--porcelain");started=perf_counter_ns()
    sizes=(6,24) if a.quick else (6,24,96)
    train_reps=(10,) if a.quick else (10,11,12,13)
    val_reps=(14,);test_reps=(15,) if a.quick else (15,16)
    cap=min(a.cap,32) if a.quick else a.cap
    train=[];val=[];dataset=[]
    for split,reps,where in (("train",train_reps,train),("validation",val_reps,val)):
        for spec in design(reps,sizes,("nominal",),a.quick):
            d=data_for(spec,cap,split);where.append(d);dataset.extend(d[-1])
    models,validation=fit(train,val,a.quick)
    traces=[];outcomes=[];contexts=[]
    for spec in design(test_reps,sizes,("nominal","stress"),a.quick):
        s,seed,ctx,plans,x,aa,yy,rr=data_for(spec,cap,"test")
        dataset.extend(rr);values=[r["actual_ticks"] for r in rr];best=min(values)
        m=len(plans)
        contexts.append(dict(**ctx,pool=m,optimum_ticks=best,
                    pool_sha256=hashlib.sha256(repr(plans).encode()).hexdigest()))
        rng=random.Random(seed+ctx["batch"]+ctx["interval_ms"]+(1000 if ctx["profile"]=="stress" else 0))
        methods=list(METHODS);rng.shuffle(methods)
        # Independent regeneration; one untimed warm-up for each method/context.
        for method in methods:
            pp,tt,_=run(s,ctx["batch"],cap,seed,method,models)
            assert pp==plans and tt[-1]["upper"]==tt[-1]["lower"]==best
        expected={}
        for trial in range(a.timing_reps):
            methods=list(METHODS);rng.shuffle(methods)
            for position,method in enumerate(methods):
                pp,tt,gen=run(s,ctx["batch"],cap,seed,method,models)
                assert pp==plans and tt[-1]["upper"]==tt[-1]["lower"]==best
                signature=[tuple(t[k] for k in ("event","chosen","upper","lower","evaluated","lb1","lb2","lb3","lb4")) for t in tt]
                if method in expected:assert signature==expected[method]
                else:expected[method]=signature
                for step,t in enumerate(tt):
                    assert 0<t["lower"]<=best<=t["upper"]==values[t["chosen"]]
                    assert (t["upper"]-best)*t["lower"]<=(t["upper"]-t["lower"])*best
                    assert 1<=t["evaluated"]<=m
                    traces.append(dict(**ctx,method=method,trial=trial,position=position,
                        pool=m,step=step,generation_ns=gen,**t))
                def emit(kind,budget,eps,t):
                    base=dict(**ctx,method=method,trial=trial,pool=m,budget_kind=kind,
                              budget=budget,epsilon_pct=eps,optimum_ticks=best)
                    if t is None:
                        outcomes.append(dict(**base,decision=False,certified=False,elapsed_ms="",
                            evaluated=0,incumbent_ticks="",lower_ticks="",regret_pct="",gap_pct=""))
                    else:
                        u=t["upper"];b=t["lower"]
                        outcomes.append(dict(**base,decision=True,certified=100*(u-b)<=eps*b,
                            elapsed_ms=t["elapsed_ns"]/1e6,evaluated=t["evaluated"],
                            incumbent_ticks=u,lower_ticks=b,regret_pct=100*(u-best)/best,
                            gap_pct=100*(u-b)/b))
                for eps in (0,5):
                    for budget in sorted({1,min(3,m),min(5,m),max(1,(m+9)//10),m}):
                        t=at_count(tt,budget,eps);assert t["evaluated"]<=budget
                        emit("evaluations",budget,eps,t)
                    for ms in (5,10,25,50,100):
                        t=at_time(tt,ms*1000000,eps)
                        assert t is None or t["elapsed_ns"]<=ms*1000000
                        emit("milliseconds",ms,eps,t)
        print(f"test rep={ctx['rep']} {ctx['topology']} n={ctx['functions']} "
              f"{ctx['profile']} interval={ctx['interval_ms']} batch={ctx['batch']}",flush=True)
    # Trial-level records retained. Aggregate technical repeats within context first.
    keyfields=("rep","topology","functions","profile","interval_ms","batch",
               "method","budget_kind","budget","epsilon_pct")
    grouped=defaultdict(list)
    for r in outcomes:grouped[tuple(r[k] for k in keyfields)].append(r)
    med=statistics.median
    per=[]
    for key,rs in grouped.items():
        have=[r for r in rs if r["decision"]]
        row=dict(zip(keyfields,key))
        row.update(trials=len(rs),decision_rate=statistics.mean(r["decision"] for r in rs),
            certification_rate=statistics.mean(r["certified"] for r in rs),
            median_elapsed_ms=med([r["elapsed_ms"] for r in have]) if have else "",
            median_regret_pct=med([r["regret_pct"] for r in have]) if have else "",
            median_gap_pct=med([r["gap_pct"] for r in have]) if have else "",
            median_evaluated=med([r["evaluated"] for r in have]) if have else "")
        per.append(row)
    ag=defaultdict(list)
    for r in per:
        ag[tuple(r[k] for k in ("profile","method","budget_kind","budget","epsilon_pct"))].append(r)
    summary=[]
    for key,rs in sorted(ag.items()):
        have=[r for r in rs if r["median_regret_pct"]!=""]
        summary.append(dict(zip(("profile","method","budget_kind","budget","epsilon_pct"),key),
            contexts=len(rs),mean_decision_rate=statistics.mean(r["decision_rate"] for r in rs),
            mean_certification_rate=statistics.mean(r["certification_rate"] for r in rs),
            mean_context_median_regret_pct=statistics.mean(r["median_regret_pct"] for r in have) if have else "",
            max_context_median_regret_pct=max(r["median_regret_pct"] for r in have) if have else "",
            median_context_median_elapsed_ms=med([r["median_elapsed_ms"] for r in have]) if have else "",
            contexts_with_decision=len(have)))
    assert git("rev-parse","HEAD")==head and git("status","--porcelain")==status
    for name,rows in (("dataset",dataset),("validation",validation),("contexts",contexts),
                      ("traces",traces),("outcomes",outcomes),("per_context",per),("summary",summary)):
        write(a.out/(name+".csv"),rows)
    report=dict(purpose="gate_c_exploratory_not_confirmatory",commit=head,git_status=status,
        python=sys.version,numpy=np.__version__,sklearn=sklearn.__version__,host=platform.platform(),
        processor=platform.processor(),quick=a.quick,cap=cap,timing_reps=a.timing_reps,
        train_reps=train_reps,validation_reps=val_reps,test_reps=test_reps,
        train_contexts=len(train),validation_contexts=len(val),test_contexts=len(contexts),
        dataset_rows=len(dataset),trace_rows=len(traces),outcome_rows=len(outcomes),
        bound_violations=0,certificate_violations=0,pool_mismatches=0,
        validation=validation,wall_seconds=(perf_counter_ns()-started)/1e9)
    (a.out/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()

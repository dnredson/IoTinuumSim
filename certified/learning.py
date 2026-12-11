"""Gate C: learned candidate ranking; exact bounds alone certify decisions."""
from math import log
from heapq import heapify, heappop, heappush
from time import perf_counter_ns
import random
import numpy as np
from certified import exact as ref, optimized as opt

FEATURES=("functions","services","edges","batch","interval_ms","network",
          "cp_ms","lb2_ms","analytic_ms","cpu0_ms","cpu1_ms","cpu2_ms",
          "link0_ms","link1_ms","count0","count1","count2",
          "max_cpu_ms","max_group","cross_edges","cores0","cores1","cores2",
          "speed0","speed1","speed2","bw0","bw1","overhead_ms")
METHODS=("random","analytic","best_bound","direct","residual",
         "progressive","progressive_analytic","progressive_residual")

def describe(s,p,n,st):
    # All features available before detailed simulation. Times per request in ms.
    m=st.scale
    cp=st.cp/m/ref.TICKS
    demands=st.demands()
    bottleneck=max([d/m/ref.TICKS for d,_ in demands]+[0.])
    analytic=cp+(n-1)/2*max(0.,bottleneck-s.interval)
    cpu=[0]*3;counts=[0]*3;net=[0,0]
    for u,k in enumerate(p.placement):
        cpu[k]+=p.cpu[u];counts[k]+=1
    for r in (*p.source,*p.sink,*(r for _,_,r in p.edges)):
        for k,t,_ in r:net[k]+=t
    x=(s.n,len(p.groups),len(p.edges),n,s.interval,s.network,cp,
       st.value(2)/(n*ref.TICKS),analytic,
       *(v/ref.TICKS for v in cpu),*(v/ref.TICKS for v in net),*counts,
       max(p.cpu)/ref.TICKS,max(map(len,p.groups)),
       sum(bool(r) for _,_,r in p.edges),*s.cores,*s.speed,*s.bandwidth,s.overhead)
    assert len(x)==len(FEATURES) and analytic>0
    return x,analytic

def scores(s,plans,n,states,method,models,seed):
    if method=="random":
        order=list(range(len(plans)));random.Random(seed).shuffle(order)
        return {i:rank for rank,i in enumerate(order)}
    if method=="analytic":
        # Do not charge the deterministic baseline for ML-only features.
        result={}
        for i,st in enumerate(states):
            cp=st.cp/st.scale/ref.TICKS
            d=max([d/st.scale/ref.TICKS for d,_ in st.demands()]+[0.])
            result[i]=log(cp+(n-1)/2*max(0.,d-s.interval))
        return result
    xx=[];aa=[]
    for p,st in zip(plans,states):
        x,a=describe(s,p,n,st);xx.append(x);aa.append(log(a))
    if method=="direct":v=models["direct"].predict(np.asarray(xx))
    elif method=="residual":v=models["residual"].predict(np.asarray(xx))+np.asarray(aa)
    else:raise ValueError(method)
    assert np.isfinite(v).all()
    return dict(enumerate(v))

def run(s,n,cap,seed,method,models):
    """Online execution, no oracle argument.

    Trace after each completed action once a feasible incumbent exists.
    Time is measured from before pool generation; trace overhead is included.
    Exact stopping is by the integer incumbent and lower bounds only.
    """
    t0=perf_counter_ns()
    plans,parts,attempts=opt.pool(s,cap,seed)
    generation_ns=perf_counter_ns()-t0
    states=[opt.BoundState(s,p,n) for p in plans]
    counts=[len(plans),0,0,0]
    alive=set(range(len(plans)));trace=[]
    upper=None;chosen=None;neval=0
    def record(lb,event):
        if upper is None:return
        b=min(upper,lb) if lb is not None else upper
        trace.append(dict(elapsed_ns=perf_counter_ns()-t0,event=event,
            chosen=chosen,upper=upper,lower=b,evaluated=neval,
            lb1=counts[0],lb2=counts[1],lb3=counts[2],lb4=counts[3]))
    def evaluate(i):
        nonlocal upper,chosen,neval
        v=ref.simulate(s,plans[i],n)
        alive.remove(i);neval+=1
        if upper is None or v<upper:upper=v;chosen=i
    if method.startswith("progressive"):
        heap=[(st.value(1),i,1) for i,st in enumerate(states)]
        heapify(heap)
        def head():
            while heap and heap[0][1] not in alive:heappop(heap)
            return heap[0][0] if heap else None
        if method!="progressive":
            # Same seeding procedure, differing ONLY in analytic/learned rank.
            # Seed is simulated directly; no proof is inferred from its score.
            ranking=scores(s,plans,n,states,method.split("_",1)[1],models,seed)
            evaluate(min(alive,key=lambda i:(ranking[i],i)))
            record(head(),"seed")
        while alive:
            lb=head()
            if upper is not None and lb>=upper:break
            lb,i,level=heappop(heap)
            if level<4:
                new=states[i].value(level+1);assert new>=lb
                counts[level]+=1
                heappush(heap,(new,i,level+1));event="refine"
            else:
                evaluate(i);event="simulate"
            record(head(),event)
    else:
        # All ranked methods use identical LB4 pruning/certification.
        lbs=[st.value(4) for st in states];counts[3]=len(plans)
        heap=[(b,i) for i,b in enumerate(lbs)];heapify(heap)
        def head():
            while heap and heap[0][1] not in alive:heappop(heap)
            return heap[0][0] if heap else None
        ranking=dict(enumerate(lbs)) if method=="best_bound" else scores(s,plans,n,states,method,models,seed)
        for i in sorted(alive,key=lambda i:(ranking[i],i)):
            lb=head()
            if upper is not None and lb>=upper:break
            if upper is not None and lbs[i]>=upper:continue
            evaluate(i);record(head(),"simulate")
    assert trace and trace[-1]["upper"]==trace[-1]["lower"]
    return plans,trace,generation_ns

def at_count(trace,budget,epsilon):
    """Stop at tolerance or first exhaustion of detailed evaluation budget."""
    for t in trace:
        if 100*(t["upper"]-t["lower"])<=epsilon*t["lower"] or t["evaluated"]>=budget:
            return t
    return trace[-1]

def at_time(trace,budget_ns,epsilon):
    """Replay completed checkpoints; not a hard real-time scheduler."""
    last=None
    for t in trace:
        if t["elapsed_ns"]>budget_ns:break
        last=t
        if 100*(t["upper"]-t["lower"])<=epsilon*t["lower"]:break
    return last

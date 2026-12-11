"""KIOS learned seeding: exact global bounds alone control pruning."""
from heapq import heapify,heappop,heappush
from time import perf_counter_ns
import math
import numpy as np
from certified import kios as k,exact as ref

METHODS=("progressive","analytic_seed","learned_seed","eager")
FEATURES=("functions","services","edges","batch","interval_ms","cp_ms","lb2_ms",
          "analytic_ms","max_group","cross_edges",
          *(f"cpu_ms_{i}" for i in range(6)),*(f"services_{i}" for i in range(6)),
          *(f"link_ms_{i}" for i in range(len(k.PAIRS))))
def analytic(st):
    cp=st.cp/st.m/ref.TICKS
    d=max([d/st.m/ref.TICKS for d,_ in st.demands()]+[0.])
    return cp+(st.n-1)/2*max(d-st.delta/st.m/ref.TICKS,0.)
def features(w,p,n,delta,st):
    cpu=[0]*6;ns=[0]*6;net=[0]*len(k.PAIRS)
    for u,d in enumerate(p.placement):cpu[d]+=p.cpu[u];ns[d]+=1
    for _,_,r in p.edges:
        for i,t,_ in r:net[i]+=t
    a=analytic(st)
    x=(w.n,len(p.groups),len(p.edges),n,delta/ref.TICKS,
       st.cp/st.m/ref.TICKS,st.value(2)/(n*ref.TICKS),a,
       max(map(len,p.groups)),sum(bool(r) for _,_,r in p.edges),
       *(x/ref.TICKS for x in cpu),*ns,*(x/ref.TICKS for x in net))
    assert len(x)==len(FEATURES) and a>0
    return x,math.log(a)

def run(w,config,profile,cap,seed,n,delta,method,model=None):
    start=perf_counter_ns()
    plans=k.pool(w,config,profile,cap,seed)[0]
    gen=perf_counter_ns()-start
    states=[k.Bound(p,n,delta) for p in plans]
    level=4 if method=="eager" else 1
    heap=[(st.value(level),i,level) for i,st in enumerate(states)];heapify(heap)
    counts=[len(plans),0,0,len(plans) if level==4 else 0]
    alive=set(range(len(plans)));upper=None;chosen=None;neval=0;trace=[]
    def head():
        while heap and heap[0][1] not in alive:heappop(heap)
        return heap[0][0] if heap else None
    def evaluate(i):
        nonlocal upper,chosen,neval
        v=k.simulate(plans[i],n,delta);alive.remove(i);neval+=1
        if upper is None or v<upper:upper=v;chosen=i
    def record(event):
        if upper is None:return
        b=head();b=upper if b is None else min(b,upper)
        trace.append(dict(elapsed_ns=perf_counter_ns()-start,event=event,chosen=chosen,
                     upper=upper,lower=b,evaluated=neval,
                     lb1=counts[0],lb2=counts[1],lb3=counts[2],lb4=counts[3]))
    if method in ("analytic_seed","learned_seed"):
        if method=="analytic_seed":
            rank=[analytic(st) for st in states]
        else:
            xx=[];aa=[]
            for p,st in zip(plans,states):
                x,a=features(w,p,n,delta,st);xx.append(x);aa.append(a)
            rank=model.predict(np.asarray(xx))+np.asarray(aa)
            assert np.isfinite(rank).all()
        evaluate(min(alive,key=lambda i:(rank[i],i)));record("seed")
    elif method not in ("progressive","eager"):raise ValueError(method)
    while alive:
        lb=head()
        if upper is not None and lb>=upper:break
        lb,i,level=heappop(heap)
        if level<4:
            new=states[i].value(level+1);assert new>=lb
            counts[level]+=1;heappush(heap,(new,i,level+1));event="refine"
        else:evaluate(i);event="simulate"
        record(event)
    assert trace and trace[-1]["upper"]==trace[-1]["lower"]
    return plans,trace,gen

def enough(t,eps):return 100*(t["upper"]-t["lower"])<=eps*t["lower"]
def at_count(trace,budget,eps):
    return next((t for t in trace if enough(t,eps) or t["evaluated"]>=budget),trace[-1])
def at_time(trace,ms,eps):
    last=None
    for t in trace:
        if t["elapsed_ns"]>ms*1000000:break
        last=t
        if enough(t,eps):break
    return last

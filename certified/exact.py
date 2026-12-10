"""Gate B: exact integer-time DES and rational lower bounds.

Time resolution: one microsecond (1000 ticks/ms). Every primitive positive
duration is rounded UP to an integer tick before scheduling. Certificates
apply to this quantized model, not the original continuous-time abstraction.
"""
from fractions import Fraction as F
from dataclasses import dataclass
from collections import deque
from itertools import count
from heapq import heappush, heappop
from math import ceil
import random
from study.model import Scenario, topology_order, links

TICKS=1000
def f(x): return F(str(x))
def ticks(ms): return ceil(ms*TICKS)

@dataclass(frozen=True)
class Plan:
    groups: tuple
    placement: tuple
    cpu: tuple
    incoming: tuple
    outgoing: tuple
    order: tuple
    # Each transfer is a tuple of (link, serialization ticks, propagation ticks).
    source: tuple
    sink: tuple
    edges: tuple

def partition(s,limit,threshold):
    order=topology_order(s.n,s.edges)
    inc=[[] for _ in order]; out=[[] for _ in order]
    for u,v,d in s.edges: inc[v].append(u);out[u].append((v,d))
    used=set();groups=[]
    for u in order:
        if u in used:continue
        g=[u];used.add(u)
        while len(g)<limit and len(out[g[-1]])==1:
            v,d=out[g[-1]][0]
            if v in used or len(inc[v])!=1 or d<threshold:break
            if sum(s.memory[x] for x in g)+s.memory[v]>max(s.mem):break
            g.append(v);used.add(v)
        groups.append(tuple(g))
    return tuple(groups)

def contract(s,groups):
    assert sorted(v for g in groups for v in g)==list(range(s.n))
    idx={v:i for i,g in enumerate(groups) for v in g}
    edges={}
    for u,v,d in s.edges:
        a,b=idx[u],idx[v]
        if a!=b:edges[a,b]=edges.get((a,b),F(0))+f(d)
    arcs=tuple((a,b,d) for (a,b),d in sorted(edges.items()))
    order=tuple(topology_order(len(groups),arcs))
    work=tuple(sum((f(s.work[v]) for v in g),F(0)) for g in groups)
    mem=tuple(sum(s.memory[v] for v in g) for g in groups)
    inc=[[] for _ in groups];out=[[] for _ in groups]
    for u,v,d in arcs:inc[v].append((u,d));out[u].append((v,d))
    return work,mem,inc,out,order

def route(s,a,b,mb):
    return tuple((k,ticks(f(s.network)*8000*mb/f(s.bandwidth[k])),
                  ticks(f(s.network)*f(s.propagation[k]))) for k in links(a,b))

def route_time(r): return sum(t+p for _,t,p in r)
def cpu_time(s,w,k): return ticks(f(s.overhead)+1000*w/f(s.speed[k]))

def placement_for(s,data,policy):
    work,mem,inc,out,order=data;where={};finish={};load=[0]*3
    for u in order:
        valid=[k for k in range(3) if mem[u]<=s.mem[k]]
        if policy=="fog":valid=[k for k in valid if k==1]
        if not valid:return None
        def completion(k):
            return max((finish[v]+route_time(route(s,where[v],k,d)) for v,d in inc[u]),
                       default=route_time(route(s,0,k,f(s.source_mb))))+cpu_time(s,work[u],k)
        if policy=="cloud":k=max(valid)
        elif policy in ("edge","fog"):k=min(valid)
        else:
            def score(k):
                end=completion(k)+(route_time(route(s,k,0,f(s.result_mb))) if not out[u] else 0)
                if policy=="load":end+=F(load[k],s.cores[k])
                return end,k
            k=min(valid,key=score)
        where[u]=k;finish[u]=completion(k);load[k]+=cpu_time(s,work[u],k)
    return tuple(where[u] for u in range(len(work)))

def build(s,groups,data,where):
    work,mem,inc,out,order=data
    assert all(mem[u]<=s.mem[k] for u,k in enumerate(where))
    cpu=tuple(cpu_time(s,w,where[u]) for u,w in enumerate(work))
    source=tuple(route(s,0,where[u],f(s.source_mb)) if not inc[u] else () for u in range(len(groups)))
    sink=tuple(route(s,where[u],0,f(s.result_mb)) if not out[u] else () for u in range(len(groups)))
    incoming=tuple(tuple((v,route(s,where[v],where[u],d)) for v,d in inc[u]) for u in range(len(groups)))
    outgoing=tuple(tuple((v,route(s,where[u],where[v],d)) for v,d in out[u]) for u in range(len(groups)))
    edges=tuple((u,v,r) for u,rs in enumerate(outgoing) for v,r in rs)
    return Plan(groups,where,cpu,incoming,outgoing,order,source,sink,edges)

def pool(s,cap,seed):
    """Nested finite candidate set, without simulated labels.

    Systematic grouping/placement seeds; then deterministic pseudorandom local
    placement perturbations of these seeds. Never pad with duplicate plans.
    """
    rng=random.Random(seed)
    partitions={}
    for limit in (1,2,3,4,6):
        for threshold in (0.,.1,.25,.5,1.):
            g=partition(s,limit,threshold)
            if g not in partitions:partitions[g]=contract(s,g)
    seeds=[];seen=set();plans=[]
    def add(g,data,w):
        if w is None or (g,w) in seen:return
        seen.add((g,w));plans.append(build(s,g,data,w))
    # Interleave grouping and policies; always include the ungrouped seeds first.
    for g,data in partitions.items():
        for policy in ("latency","load","cloud","edge","fog"):
            w=placement_for(s,data,policy)
            if w is not None:
                seeds.append((g,data,w))
                if len(plans)<cap:add(g,data,w)
    attempts=0
    while len(plans)<cap and attempts<cap*30:
        attempts+=1
        g,data,w=rng.choice(seeds);w=list(w)
        for u in rng.sample(range(len(w)),min(len(w),rng.choice((1,2,3)))):
            valid=[k for k in range(3) if data[1][u]<=s.mem[k] and k!=w[u]]
            if valid:w[u]=rng.choice(valid)
        add(g,data,tuple(w))
    return plans,len(partitions),attempts

class Engine:
    def __init__(self):self.now=0;self.events=[];self.seq=count()
    def at(self,t,fn):heappush(self.events,(t,next(self.seq),fn))
    def run(self):
        while self.events:
            self.now,_,fn=heappop(self.events);fn()
class Resource:
    def __init__(self,e,cap):self.e=e;self.cap=cap;self.active=0;self.q=deque()
    def request(self,d,done):self.q.append((d,done));self.dispatch()
    def dispatch(self):
        while self.q and self.active<self.cap:
            d,done=self.q.popleft();self.active+=1
            def release(done=done):
                self.active-=1;self.dispatch();done()
            self.e.at(self.e.now+d,release)

def simulate(s,p,n):
    """Return integer SUM of response times; divide by n for mean."""
    e=Engine();cpu=[Resource(e,k) for k in s.cores];net=[Resource(e,1) for _ in range(2)]
    lat=[];delta=ticks(f(s.interval))
    def send(r,done):
        def hop(i):
            if i==len(r):done();return
            k,t,prop=r[i]
            net[k].request(t,lambda:e.at(e.now+prop,lambda:hop(i+1)))
        hop(0)
    def launch(a):
        remaining=[len(x) or 1 for x in p.incoming]
        sinks=[sum(not x for x in p.outgoing)]
        def complete():
            sinks[0]-=1
            if sinks[0]==0:lat.append(e.now-a)
        def ready(u):
            remaining[u]-=1
            if remaining[u]==0:
                def done():
                    if not p.outgoing[u]:send(p.sink[u],complete)
                    for v,r in p.outgoing[u]:send(r,lambda v=v:ready(v))
                cpu[p.placement[u]].request(p.cpu[u],done)
        for u in p.order:
            if not p.incoming[u]:send(p.source[u],lambda u=u:ready(u))
    for i in range(n):
        a=i*delta;e.at(a,lambda a=a:launch(a))
    e.run()
    assert len(lat)==n and all(x>0 and isinstance(x,int) for x in lat)
    return sum(lat)

def bounds(s,p,n):
    """All bounds on SUM of response times, exact rational arithmetic."""
    start={};end={};tail={}
    for u in p.order:
        start[u]=max((end[v]+route_time(r) for v,r in p.incoming[u]),default=route_time(p.source[u]))
        end[u]=start[u]+p.cpu[u]
    for u in reversed(p.order):
        tail[u]=max((route_time(r)+p.cpu[v]+tail[v] for v,r in p.outgoing[u]),default=route_time(p.sink[u]))
    cp=max(end[u]+tail[u] for u in p.order if not p.outgoing[u])
    resources=[]
    for k in range(3):
        tasks=[u for u in p.order if p.placement[u]==k]
        if tasks:resources.append((F(sum(p.cpu[u] for u in tasks),s.cores[k]),
                                   min(start[u] for u in tasks),min(tail[u] for u in tasks)))
    net=[0,0]
    for r in list(p.source)+list(p.sink)+[r for _,_,r in p.edges]:
        for k,t,_ in r:net[k]+=t
    resources.extend((F(d),0,0) for d in net if d)
    delta=ticks(f(s.interval))
    basic=max([F(cp*n)]+[n*d+F(n*(n-1),2)*max(d-delta,0) for d,_,_ in resources])
    ordered=sum(max([F(cp)]+[d+i*max(d-delta,0) for d,_,_ in resources]) for i in range(n))
    offset=sum(max([F(cp)]+[a+b+d+i*max(d-delta,0) for d,a,b in resources]) for i in range(n))
    # Integer objective: rounding the lower bound UP is exact and safe.
    return tuple(map(ceil,(F(cp*n),basic,ordered,offset)))

def search(s,plans,n,level=3,epsilon=0,budget=None,oracle=None):
    """Best-bound search. oracle is allowed only for explicitly offline ablation."""
    lbs=[bounds(s,p,n)[level] for p in plans]
    return search_precomputed(lbs,lambda i:simulate(s,plans[i],n) if oracle is None else oracle[i],epsilon,budget)

def search_precomputed(lbs,evaluate_one,epsilon=0,budget=None):
    if not lbs or (budget is not None and budget<1):raise ValueError("empty pool or budget")
    order=sorted(range(len(lbs)),key=lambda i:(lbs[i],i))
    upper=None;chosen=None;evaluated=0;budget=len(lbs) if budget is None else budget
    for j,i in enumerate(order):
        if upper is not None and (lbs[i]>=upper or 100*(upper-lbs[i])<=epsilon*lbs[i]):
            return chosen,upper,min(upper,lbs[i]),evaluated
        if evaluated>=budget:return chosen,upper,min(upper,lbs[i]),evaluated
        v=evaluate_one(i)
        evaluated+=1
        if upper is None or v<upper:upper=v;chosen=i
    return chosen,upper,upper,evaluated

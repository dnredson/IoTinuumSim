"""Gate B.1: equivalent cached candidate generation and exact integer bounds.

No global cache, no simulation labels in generation or pruning.
"""
from functools import lru_cache
from math import lcm
from heapq import heapify, heappop, heappush
import random
from certified import exact as ref
from study.model import topology_order

def ceildiv(a,b): return -(-a//b)

def pool(s,cap,seed):
    """Same ordered plans, partitions and perturbation attempts as Gate B."""
    rng=random.Random(seed)
    # Per-call caches include a fixed scenario; no cross-method/trial reuse.
    route=lru_cache(None)(lambda a,b,d:ref.route(s,a,b,d))
    cpu=lru_cache(None)(lambda w,k:ref.cpu_time(s,w,k))
    src=ref.f(s.source_mb);sink=ref.f(s.result_mb)
    order=topology_order(s.n,s.edges)
    inc=[[] for _ in order];out=[[] for _ in order]
    for u,v,d in s.edges:inc[v].append(u);out[u].append((v,d))
    def partition(limit,threshold):
        used=set();groups=[]
        for u in order:
            if u in used:continue
            g=[u];used.add(u);mem=s.memory[u]
            while len(g)<limit and len(out[g[-1]])==1:
                v,d=out[g[-1]][0]
                if v in used or len(inc[v])!=1 or d<threshold:break
                if mem+s.memory[v]>max(s.mem):break
                g.append(v);used.add(v);mem+=s.memory[v]
            groups.append(tuple(g))
        return tuple(groups)
    partitions={}
    for limit in (1,2,3,4,6):
        for threshold in (0.,.1,.25,.5,1.):
            g=partition(limit,threshold)
            if g not in partitions:partitions[g]=ref.contract(s,g)
    def placement(data,policy):
        work,mem,ins,outs,order=data
        where={};finish={};load=[0]*3
        scale=lcm(*s.cores)
        for u in order:
            valid=[k for k in range(3) if mem[u]<=s.mem[k]]
            if policy=="fog":valid=[k for k in valid if k==1]
            if not valid:return None
            def completion(k):
                return max((finish[v]+ref.route_time(route(where[v],k,d)) for v,d in ins[u]),
                           default=ref.route_time(route(0,k,src)))+cpu(work[u],k)
            if policy=="cloud":k=max(valid)
            elif policy in ("edge","fog"):k=min(valid)
            else:
                def score(k):
                    end=completion(k)+(ref.route_time(route(k,0,sink)) if not outs[u] else 0)
                    return end*scale+(load[k]*(scale//s.cores[k]) if policy=="load" else 0),k
                k=min(valid,key=score)
            where[u]=k;finish[u]=completion(k);load[k]+=cpu(work[u],k)
        return tuple(where[u] for u in range(len(work)))
    seeds=[];seen=set();plans=[]
    def add(g,data,w):
        if w is None or (g,w) in seen:return
        seen.add((g,w))
        work,mem,ins,outs,order=data
        assert all(mem[u]<=s.mem[k] for u,k in enumerate(w))
        durations=tuple(cpu(x,w[u]) for u,x in enumerate(work))
        source=tuple(route(0,w[u],src) if not ins[u] else () for u in range(len(g)))
        target=tuple(route(w[u],0,sink) if not outs[u] else () for u in range(len(g)))
        incoming=tuple(tuple((v,route(w[v],w[u],d)) for v,d in ins[u]) for u in range(len(g)))
        outgoing=tuple(tuple((v,route(w[u],w[v],d)) for v,d in outs[u]) for u in range(len(g)))
        edges=tuple((u,v,r) for u,rs in enumerate(outgoing) for v,r in rs)
        plans.append(ref.Plan(g,w,durations,incoming,outgoing,order,source,target,edges))
    for g,data in partitions.items():
        for policy in ("latency","load","cloud","edge","fog"):
            w=placement(data,policy)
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

class BoundState:
    """Common denominator LCM of CPU slot counts, link denominator 1.

    All intermediate scaled resource demands are integers. Round up ONCE,
    after summing, because the objective is an integer sum of latencies.
    """
    def __init__(self,s,p,n):
        self.s=s;self.p=p;self.n=n
        self.scale=lcm(*s.cores)
        self.delta=ref.ticks(ref.f(s.interval))*self.scale
        start={};end={}
        for u in p.order:
            start[u]=max((end[v]+ref.route_time(r) for v,r in p.incoming[u]),
                         default=ref.route_time(p.source[u]))
            end[u]=start[u]+p.cpu[u]
        self.start=start
        self.cp=max(end[u]+ref.route_time(p.sink[u]) for u in p.order if not p.outgoing[u])*self.scale
        self.resources=None
    def demands(self):
        if self.resources is None:
            p=self.p;s=self.s;m=self.scale
            by=[[] for _ in s.cores]
            for u in p.order:by[p.placement[u]].append(u)
            rs=[(sum(p.cpu[u] for u in us)*(m//s.cores[k]),tuple(us))
                for k,us in enumerate(by) if us]
            net=[0,0]
            for r in (*p.source,*p.sink,*(r for _,_,r in p.edges)):
                for k,t,_ in r:net[k]+=t
            rs.extend((d*m,()) for d in net if d)
            self.resources=rs
        return self.resources
    def value(self,level):
        n=self.n;m=self.scale;cp=self.cp;delta=self.delta
        if level==1:return ceildiv(cp*n,m)
        rs=self.demands()
        if level==2:
            return ceildiv(max([cp*n]+[n*d+n*(n-1)//2*max(d-delta,0) for d,_ in rs]),m)
        offsets=[0]*len(rs)
        if level==4:
            p=self.p;tail={}
            for u in reversed(p.order):
                tail[u]=max((ref.route_time(r)+p.cpu[v]+tail[v] for v,r in p.outgoing[u]),
                            default=ref.route_time(p.sink[u]))
            offsets=[(min(self.start[u] for u in us)+min(tail[u] for u in us))*m if us else 0
                     for _,us in rs]
        elif level!=3:raise ValueError(level)
        terms=[(d+a,max(d-delta,0)) for (d,_),a in zip(rs,offsets)]
        return ceildiv(sum(max([cp]+[base+i*slope for base,slope in terms])
                           for i in range(n)),m)

def eager(s,plans,n,epsilon=0,budget=None):
    lbs=[BoundState(s,p,n).value(4) for p in plans]
    q=ref.search_precomputed(lbs,lambda i:ref.simulate(s,plans[i],n),epsilon,budget)
    return q,(len(plans),0,0,len(plans))

def progressive(s,plans,n,epsilon=0,budget=None):
    """Best-first lazy refinement; heap stores valid lower bounds for all unseen plans.

    A candidate must reach LB4 before simulation. Refine only the smallest
    current bound. No evaluation after detailed-evaluation budget exhaustion.
    """
    if not plans or (budget is not None and budget<1):raise ValueError("empty pool or budget")
    budget=len(plans) if budget is None else budget
    states=[BoundState(s,p,n) for p in plans]
    heap=[(st.value(1),i,1) for i,st in enumerate(states)]
    heapify(heap);counts=[len(plans),0,0,0]
    upper=None;chosen=None;neval=0
    while heap:
        lb,i,level=heap[0]
        if upper is not None:
            b=min(upper,lb)
            if 100*(upper-b)<=epsilon*b or neval>=budget:
                return (chosen,upper,b,neval),tuple(counts)
        heappop(heap)
        if level<4:
            new=states[i].value(level+1);assert new>=lb
            counts[level]+=1
            heappush(heap,(new,i,level+1))
            continue
        v=ref.simulate(s,plans[i],n)
        neval+=1
        if upper is None or v<upper:upper=v;chosen=i
    return (chosen,upper,upper,neval),tuple(counts)

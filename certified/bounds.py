"""Exploratory V3 bounds for the unchanged v2 deterministic DES."""
import math
from study.model import prepare, links, transfer, topology_order, N_REQUESTS

def components(s,plan):
    groups,edges,work,mem,inc,out,placement,finish=plan
    duration=[s.overhead+1000*w/s.speed[placement[u]] for u,w in enumerate(work)]
    tail={}
    for u in reversed(topology_order(len(groups),edges)):
        k=placement[u]
        tail[u]=max((transfer(s,k,placement[v],d)+duration[v]+tail[v]
                     for v,d in out[u]),default=transfer(s,k,0,s.result_mb))
    cp=max(finish[u]+tail[u] for u in range(len(groups)) if not out[u])
    # For each CPU, all its operations start no earlier than alpha after
    # request release and each has at least beta remaining after completion.
    resources=[]
    for k in range(3):
        tasks=[u for u in range(len(groups)) if placement[u]==k]
        if tasks:
            resources.append((sum(duration[u] for u in tasks)/s.cores[k],
                              max(0.,min(finish[u]-duration[u] for u in tasks)),
                              min(tail[u] for u in tasks)))
    net=[0.,0.]
    for u in range(len(groups)):
        k=placement[u]
        transfers=[(placement[v],k,d) for v,d in inc[u]]
        if not inc[u]: transfers.append((0,k,s.source_mb))
        if not out[u]: transfers.append((k,0,s.result_mb))
        for a,b,d in transfers:
            for j in links(a,b): net[j]+=s.network*8000*d/s.bandwidth[j]
    resources.extend((d,0.,0.) for d in net if d>0)
    return cp,resources

def lower_bounds(s,plan,requests=N_REQUESTS):
    if requests<1 or s.interval<0: raise ValueError("invalid batch")
    cp,rs=components(s,plan)
    delta=s.interval
    # Relative to the kth arrival, lower bound for kth sorted completion.
    def order_bound(k,offsets):
        return max([cp]+[(a+b if offsets else 0.)+d+(k-1)*max(d-delta,0.)
                         for d,a,b in rs])
    basic=max([cp]+[d+(requests-1)/2*max(d-delta,0.) for d,_,_ in rs])
    ordered=sum(order_bound(k,False) for k in range(1,requests+1))/requests
    offset=sum(order_bound(k,True) for k in range(1,requests+1))/requests
    # Engineering margin only; mathematical proof is in real arithmetic.
    # Not a formally verified floating-point interval implementation.
    lb=max(0.,offset-1e-9*max(1.,offset))
    return dict(cp=cp,workload=basic,ordered=ordered,offset=offset,lb=lb,
                heuristic=cp+(requests-1)/2*max(0.,max([d for d,_,_ in rs]+[0.])-delta))

def bound_for(s,fusion,policy,threshold=.25,requests=N_REQUESTS):
    plan=prepare(s,fusion,policy,threshold)
    if plan is None: return None
    return lower_bounds(s,plan,requests)

def certificate(upper,remaining):
    lower=min([upper]+list(remaining))
    if lower<=0: return math.inf
    return max(0.,100*(upper/lower-1))

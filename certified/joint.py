"""Controlled grouping/placement ablation on KIOS; no learned or oracle input."""
from certified import kios as k, exact as ref
from study.model import topology_order

ARMS=("fixed","group_fixed","placement_only","joint")
def build(w,groups,where,config,profile):
    assert sorted(u for g in groups for u in g)==list(range(w.n))
    assert all(d in k.eligibility(w,g,config) for g,d in zip(groups,where))
    idx={u:i for i,g in enumerate(groups) for u in g};arcs={}
    for u,v,d in w.edges:
        a,b=idx[u],idx[v]
        if a!=b:arcs[a,b]=arcs.get((a,b),k.F(0))+d
    edges=tuple((a,b,d) for (a,b),d in sorted(arcs.items()))
    order=tuple(topology_order(len(groups),edges))
    ins=[[] for _ in groups];outs=[[] for _ in groups]
    for u,v,d in edges:
        r=k.route(where[u],where[v],d,profile)
        ins[v].append((u,r));outs[u].append((v,r))
    cpu=tuple(ref.ticks(sum(w.latency[u][d] for u in g)) for g,d in zip(groups,where))
    empty=((),)*len(groups)
    return ref.Plan(groups,where,cpu,tuple(map(tuple,ins)),tuple(map(tuple,outs)),order,empty,empty,
                    tuple((u,v,r) for u,rr in enumerate(outs) for v,r in rr))

def task_placement(p):
    return {u:d for g,d in zip(p.groups,p.placement) for u in g}

def expand(w,p,config,profile):
    where=task_placement(p)
    order=tuple(topology_order(w.n,w.edges))
    return build(w,tuple((u,) for u in order),tuple(where[u] for u in order),config,profile)

def fixed_pools(w,config,profile,cap,seed,grouped):
    # Fixed mapping = queue-free latency-greedy singleton seed, chosen without labels.
    base=k.pool(w,config,profile,1,seed,grouping=False)[0][0]
    if not grouped:return [base]
    where=task_placement(base);order=tuple(topology_order(w.n,w.edges))
    inc=[[] for _ in order];out=[[] for _ in order]
    for u,v,d in w.edges:inc[v].append(u);out[u].append((v,d))
    plans=[base];seen={base.groups}
    for limit in (2,3,4,6):
        for threshold in (0,40,80,160):
            used=set();gs=[]
            for u in order:
                if u in used:continue
                g=(u,);used.add(u)
                while len(g)<limit and len(out[g[-1]])==1:
                    v,d=out[g[-1]][0]
                    if v in used or len(inc[v])!=1 or d<threshold or where[v]!=where[u]:break
                    if where[u] not in k.eligibility(w,g+(v,),config):break
                    g=g+(v,);used.add(v)
                gs.append(g)
            groups=tuple(gs)
            if groups not in seen and len(plans)<cap:
                seen.add(groups);plans.append(build(w,groups,tuple(where[g[0]] for g in groups),config,profile))
    return plans

def pool(w,config,profile,cap,seed,arm):
    if arm=="fixed":return fixed_pools(w,config,profile,cap,seed,False)
    if arm=="group_fixed":return fixed_pools(w,config,profile,cap,seed,True)
    if arm=="placement_only":return k.pool(w,config,profile,cap,seed,grouping=False)[0]
    if arm=="joint":return k.pool(w,config,profile,cap,seed)[0]
    raise ValueError(arm)

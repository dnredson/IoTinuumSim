"""Gate B independent graph generator. Parameters remain synthetic."""
from dataclasses import replace
import random
from study.model import Scenario,topology_order

def make(rep,top,n,profile,interval):
    rng=random.Random(73000+rep*10000+n*10+("linear","branch","fork_join").index(top))
    if top=="linear": arcs=[(i,i+1) for i in range(n-1)]
    elif top=="branch":
        m=n//2
        arcs=[(0,1),(0,m)]+[(i,i+1) for i in range(1,m-1)]
        arcs += [(i,i+1) for i in range(m,n-1)]+[(m-1,n-1)]
    else:
        # Repeated fork-join stages with paths of length two when possible.
        arcs=[];root=0;next_id=1
        while n-next_id>=5:
            a,b,c,d,j=range(next_id,next_id+5)
            arcs.extend(((root,a),(a,b),(root,c),(c,d),(b,j),(d,j)))
            root=j;next_id+=5
        while next_id<n:
            arcs.append((root,next_id));root=next_id;next_id+=1
    work=tuple(round(rng.uniform(1,30),5) for _ in range(n))
    mem=tuple(rng.choice((24,48,80)) for _ in range(n))
    edges=tuple((u,v,round(10**rng.uniform(-2,.4),6)) for u,v in sorted(set(arcs)))
    topology_order(n,edges)
    s=Scenario(rep,top,work,mem,edges,1.,interval)
    if profile=="stress":s=replace(s,speed=(75.,300.,1200.),cores=(1,2,2),bandwidth=(5.,25.),overhead=5.,profile=profile)
    return s

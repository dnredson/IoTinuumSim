"""Deterministic discrete-event pilot for finite DAG workloads. Units: ms, MB, Mbps."""
from dataclasses import dataclass, replace
from collections import deque
import heapq
import itertools
import random
import math

FUSIONS = ("none", "pairs", "traffic")
POLICIES = ("cloud", "edge", "latency")
CANDIDATES = tuple(f+"+"+p for f in FUSIONS for p in POLICIES)
TOPOLOGIES = ("linear", "branch", "fork_join")
NETWORKS = (0.5, 1.0, 3.0)
INTERVALS = (20.0, 200.0)
N_REQUESTS = 6
FEATURES = ("n", "edges", "depth", "total_work", "max_work", "total_mem",
            "total_data", "max_data", "network", "interval", "mist_speed",
            "fog_speed", "cloud_speed", "overhead", "mist_cores", "fog_cores",
            "cloud_cores", "mist_mem", "fog_mem", "cloud_mem", "bw0", "bw1",
            "prop0", "prop1")

@dataclass(frozen=True)
class Scenario:
    group: int
    topology: str
    work: tuple
    memory: tuple
    edges: tuple
    network: float
    interval: float
    speed: tuple = (100.0, 400.0, 1600.0)
    cores: tuple = (1, 2, 4)
    mem: tuple = (128, 512, 4096)
    bandwidth: tuple = (10.0, 50.0)
    propagation: tuple = (5.0, 40.0)
    overhead: float = 2.0
    profile: str = "nominal"
    source_mb: float = 0.05
    result_mb: float = 0.01

    @property
    def n(self): return len(self.work)

def make_scenario(group, network, interval, profile="nominal"):
    rng = random.Random(41000+group)
    topology = TOPOLOGIES[group % 3]
    n = (6, 9, 12)[(group//3)%3]
    work_scale = (0.5, 1.0, 4.0)[(group//9)%3]
    data_scale = (0.2, 1.0, 5.0)[(group//27)%3]
    if topology == "linear":
        arcs = [(i,i+1) for i in range(n-1)]
    elif topology == "branch":
        # root, two branches of unequal length, common terminal; one extra cross-edge
        m = n//2
        arcs = [(0,1),(0,m)] + [(i,i+1) for i in range(1,m-1)]
        arcs += [(i,i+1) for i in range(m,n-1)] + [(m-1,n-1)]
        if m+1 < n-1: arcs.append((1,m+1))
    else:
        # repeated fork/join layers; every vertex reachable from root and reaches sink
        layers = [[0]]
        rest = list(range(1,n-1))
        while rest:
            layers.append(rest[:2]); rest=rest[2:]
        layers.append([n-1])
        arcs = [(u,v) for a,b in zip(layers,layers[1:]) for u in a for v in b]
    work = tuple(round(rng.uniform(2,15)*work_scale,5) for _ in range(n))
    memory = tuple(rng.choice((24,48,80)) for _ in range(n))
    edges = tuple((u,v,round(rng.uniform(.01,.5)*data_scale,6)) for u,v in sorted(set(arcs)))
    s = Scenario(group,topology,work,memory,edges,network,interval)
    if profile == "stress":
        # deliberately shifted capacity/network/overhead; not measured hardware
        s = replace(s, speed=(75.,300.,1200.), cores=(1,2,2),
                    bandwidth=(5.,25.), overhead=5., profile=profile)
    elif profile != "nominal":
        raise ValueError(profile)
    return s

def topology_order(n, edges):
    incoming=[0]*n; adj=[[] for _ in range(n)]
    for u,v,_ in edges:
        if not (0<=u<n and 0<=v<n) or u==v: raise ValueError("invalid edge")
        incoming[v]+=1; adj[u].append(v)
    q=[i for i,k in enumerate(incoming) if k==0]; heapq.heapify(q); order=[]
    while q:
        u=heapq.heappop(q); order.append(u)
        for v in adj[u]:
            incoming[v]-=1
            if incoming[v]==0: heapq.heappush(q,v)
    if len(order)!=n: raise ValueError("cycle")
    return order

def grouping(s, mode, threshold=.25):
    if mode not in FUSIONS: raise ValueError(mode)
    order=topology_order(s.n,s.edges)
    inc=[[] for _ in order]; out=[[] for _ in order]
    for u,v,d in s.edges: inc[v].append(u); out[u].append((v,d))
    used=set(); groups=[]
    for u in order:
        if u in used: continue
        g=[u]; used.add(u)
        # Only contract non-branching chains. This preserves the DAG and avoids
        # serializing two originally parallel functions inside one service.
        limit={"none":1,"pairs":2,"traffic":3}[mode]
        while len(g)<limit and len(out[g[-1]])==1:
            v,d=out[g[-1]][0]
            if v in used or len(inc[v])!=1: break
            if mode=="traffic" and d<threshold: break
            g.append(v); used.add(v)
        groups.append(tuple(g))
    idx={v:k for k,g in enumerate(groups) for v in g}
    arcs={}
    for u,v,d in s.edges:
        a,b=idx[u],idx[v]
        if a!=b: arcs[a,b]=arcs.get((a,b),0.)+d
    edges=tuple((a,b,d) for (a,b),d in sorted(arcs.items()))
    topology_order(len(groups),edges)
    assert sorted(idx)==list(range(s.n)) and sum(map(len,groups))==s.n
    work=tuple(sum(s.work[v] for v in g) for g in groups)
    mem=tuple(sum(s.memory[v] for v in g) for g in groups)
    return groups,edges,work,mem

def links(a,b):
    return list(range(a,b)) if a<b else list(range(a-1,b-1,-1))

def hop_time(s,k,mb):
    return s.network*(s.propagation[k]+8000*mb/s.bandwidth[k])

def transfer(s,a,b,mb):
    return sum(hop_time(s,k,mb) for k in links(a,b))

def prepare(s,fusion,policy,threshold=.25):
    groups,edges,work,mem=grouping(s,fusion,threshold)
    n=len(groups); order=topology_order(n,edges)
    inc=[[] for _ in groups]; out=[[] for _ in groups]
    for u,v,d in edges: inc[v].append((u,d)); out[u].append((v,d))
    placement={}; finish={}
    for u in order:
        valid=[k for k in range(3) if mem[u]<=s.mem[k]]
        if policy=="fog_fixed": valid=[k for k in valid if k==1]
        if not valid: return None
        def estimate(k):
            ready=max((finish[v]+transfer(s,placement[v],k,d) for v,d in inc[u]),
                      default=transfer(s,0,k,s.source_mb))
            return ready+s.overhead+1000*work[u]/s.speed[k]+(
                transfer(s,k,0,s.result_mb) if not out[u] else 0.)
        if policy=="cloud": k=max(valid)
        elif policy in ("edge","fog_fixed"): k=min(valid)
        elif policy=="latency": k=min(valid,key=lambda k:(estimate(k),k))
        else: raise ValueError(policy)
        placement[u]=k
        finish[u]=max((finish[v]+transfer(s,placement[v],k,d) for v,d in inc[u]),
                      default=transfer(s,0,k,s.source_mb))+s.overhead+1000*work[u]/s.speed[k]
    return groups,edges,work,mem,inc,out,placement,finish

class Engine:
    """Events ordered by simulated time then insertion order. FIFO resource queues."""
    def __init__(self):
        self.now=0.; self.q=[]; self.seq=itertools.count()
    def at(self,t,fn):
        heapq.heappush(self.q,(t,next(self.seq),fn))
    def run(self):
        while self.q:
            self.now,_,fn=heapq.heappop(self.q); fn()

class Resource:
    def __init__(self,eng,capacity):
        self.eng=eng; self.capacity=capacity; self.active=0; self.queue=deque()
    def request(self,duration,done):
        self.queue.append((duration,done)); self.dispatch()
    def dispatch(self):
        while self.queue and self.active<self.capacity:
            duration,done=self.queue.popleft(); self.active+=1
            def release(done=done):
                self.active-=1; self.dispatch(); done()
            self.eng.at(self.eng.now+duration,release)

def percentile(values,p):
    ordered=sorted(values); x=(len(ordered)-1)*p
    lo=int(x); hi=min(lo+1,len(ordered)-1)
    return ordered[lo]+(x-lo)*(ordered[hi]-ordered[lo])

def evaluate(s,fusion,policy,threshold=.25,requests=N_REQUESTS):
    plan=prepare(s,fusion,policy,threshold)
    if plan is None:
        return dict(feasible=False, services=len(grouping(s,fusion,threshold)[0]),
                    mean_ms=None,p95_ms=None,traffic_mb_hop=None,placement="")
    groups,edges,work,mem,inc,out,placement,finish=plan
    eng=Engine(); cpus=[Resource(eng,k) for k in s.cores]
    nets=[Resource(eng,1) for _ in range(2)]
    lat=[]; traffic=[0.]
    def send(a,b,mb,done):
        route=links(a,b); traffic[0]+=mb*len(route)
        def hop(i):
            if i==len(route): done(); return
            k=route[i]
            # bandwidth occupies link; propagation does not occupy it
            nets[k].request(s.network*8000*mb/s.bandwidth[k],
                lambda:eng.at(eng.now+s.network*s.propagation[k],lambda:hop(i+1)))
        hop(0)
    def launch(arrival):
        remaining=[len(x) or 1 for x in inc]
        sinks=[sum(not x for x in out)]
        def sink_done():
            sinks[0]-=1
            if sinks[0]==0: lat.append(eng.now-arrival)
        def ready(u):
            remaining[u]-=1
            if remaining[u]==0:
                k=placement[u]
                def done():
                    if not out[u]: send(k,0,s.result_mb,sink_done)
                    for v,d in out[u]:
                        send(k,placement[v],d,lambda v=v:ready(v))
                cpus[k].request(s.overhead+1000*work[u]/s.speed[k],done)
        for u in range(len(groups)):
            if not inc[u]: send(0,placement[u],s.source_mb,lambda u=u:ready(u))
    for r in range(requests):
        arrival=r*s.interval
        eng.at(arrival,lambda arrival=arrival:launch(arrival))
    eng.run()
    if len(lat)!=requests: raise RuntimeError("incomplete requests")
    return dict(feasible=True,services=len(groups),mean_ms=sum(lat)/requests,
                p95_ms=percentile(lat,.95),traffic_mb_hop=traffic[0]/requests,
                placement="/".join(str(placement[u]) for u in range(len(groups))))

def fast_estimate(s,fusion,policy):
    """Queue-free critical path plus a fluid bottleneck penalty; no simulation labels."""
    plan=prepare(s,fusion,policy)
    if plan is None: return math.inf
    groups,edges,work,mem,inc,out,placement,finish=plan
    cpu=[0.]*3; net=[0.]*2
    for u in range(len(groups)):
        k=placement[u]; cpu[k]+=s.overhead+1000*work[u]/s.speed[k]
        transfers=list((placement[v],k,d) for v,d in inc[u])
        if not inc[u]: transfers.append((0,k,s.source_mb))
        if not out[u]: transfers.append((k,0,s.result_mb))
        for a,b,d in transfers:
            for j in links(a,b): net[j]+=s.network*8000*d/s.bandwidth[j]
    path=max(finish[u]+transfer(s,placement[u],0,s.result_mb)
             for u in range(len(groups)) if not out[u])
    bottleneck=max([cpu[k]/s.cores[k] for k in range(3)]+net)
    return path+(N_REQUESTS-1)/2*max(0.,bottleneck-s.interval)

def deterministic_choice(s):
    return min(CANDIDATES,key=lambda c:(fast_estimate(s,*c.split("+")),c))

def candidates(s):
    return {c:evaluate(s,*c.split("+")) for c in CANDIDATES}

def features(s):
    depths=[1]*s.n
    for u in topology_order(s.n,s.edges):
        for a,b,_ in s.edges:
            if a==u: depths[b]=max(depths[b],depths[a]+1)
    data=[d for _,_,d in s.edges]
    return [s.n,len(data),max(depths),sum(s.work),max(s.work),sum(s.memory),
            sum(data),max(data,default=0.),s.network,s.interval,*s.speed,
            s.overhead,*s.cores,*s.mem,*s.bandwidth,*s.propagation]

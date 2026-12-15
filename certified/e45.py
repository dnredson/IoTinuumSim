"""E4/E5: KIOS-only differential DES verification and observability.

The legacy evaluator remains unchanged. All times are integer microseconds.
SimPy supplies the independent clock/event queue, not the FIFO policy:
explicit FIFO dispatch is required to match the legacy same-tick semantics.
No physical-system validation is implied.
"""
from collections import deque, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import ceil
from statistics import mean
from certified import exact as ref, kios as k


@dataclass
class Operation:
    request: int
    kind: str
    resource: int
    service: int
    parent: int
    hop: int
    submitted: int
    started: int
    finished: int

    @property
    def key(self):
        return (self.request, self.kind, self.resource, self.service,
                self.parent, self.hop)

    @property
    def wait(self):
        return self.started - self.submitted


@dataclass
class Result:
    arrivals: tuple
    completion: tuple
    operations: list

    @property
    def latencies(self):
        return tuple(b-a for a,b in zip(self.arrivals,self.completion))

    @property
    def total(self):
        return sum(self.latencies)

    @property
    def horizon(self):
        return max(self.completion)-min(self.arrivals)


def validate_inputs(p, arrivals):
    if not arrivals or arrivals[0] != 0 or any(type(x) is not int or x < 0 for x in arrivals):
        raise ValueError("arrival ticks must be nonnegative integers starting at zero")
    if tuple(sorted(arrivals)) != tuple(arrivals):
        raise ValueError("arrivals must be ordered")
    if any(p.source) or any(p.sink):
        raise ValueError("E4/E5 are KIOS-only: no external source/sink transfers")
    if any(x <= 0 for x in p.cpu):
        raise ValueError("positive CPU duration required")


class MeteredResource(ref.Resource):
    """Observe legacy FIFO operations without modifying exact.py."""
    def __init__(self, engine, cap, kind, index, operations):
        self.kind, self.index, self.operations = kind,index,operations
        super().__init__(engine,cap)

    def submit(self, duration, identity, done):
        record = Operation(identity[0],self.kind,self.index,*identity[1:],
                           self.e.now,-1,-1)
        self.operations.append(record)
        self.q.append((duration,record,done))
        self.dispatch()

    def dispatch(self):
        # Same dispatch/release ordering as exact.Resource; only add observers.
        while self.q and self.active < self.cap:
            duration, record, done = self.q.popleft()
            self.active += 1
            record.started = self.e.now
            def release(record=record,done=done):
                record.finished = self.e.now
                self.active -= 1
                self.dispatch()
                done()
            self.e.at(self.e.now+duration,release)


def instrumented(p, arrivals):
    """Original KIOS event semantics, with per-request and operation records."""
    arrivals=tuple(arrivals)
    validate_inputs(p,arrivals)
    e=ref.Engine()
    ops=[]
    cpu=[MeteredResource(e,c,"cpu",i,ops) for i,c in enumerate(k.CORES)]
    net=[MeteredResource(e,1,"link",i,ops) for i in range(len(k.PAIRS))]
    completion=[None]*len(arrivals)

    def launch(r):
        pending=[len(x) or 1 for x in p.incoming]
        sinks=sum(not x for x in p.outgoing)
        def complete():
            nonlocal sinks
            sinks-=1
            if sinks==0:
                completion[r]=e.now
        def transmit(u,v,route):
            def hop(i):
                if i==len(route):
                    ready(v)
                    return
                link,duration,prop=route[i]
                net[link].submit(duration,(r,v,u,i),
                    lambda:e.at(e.now+prop,lambda:hop(i+1)))
            hop(0)
        def ready(u):
            pending[u]-=1
            if pending[u]==0:
                def done():
                    if not p.outgoing[u]:
                        complete()
                    for v,route in p.outgoing[u]:
                        transmit(u,v,route)
                cpu[p.placement[u]].submit(p.cpu[u],(r,u,-1,-1),done)
        for u in p.order:
            if not p.incoming[u]:
                ready(u)
    for r,a in enumerate(arrivals):
        e.at(a,lambda r=r:launch(r))
    e.run()
    if any(x is None for x in completion):
        raise RuntimeError("incomplete instrumented requests")
    return Result(arrivals,tuple(completion),ops)


def simpy_reference(p, arrivals):
    """Independent SimPy Environment, callbacks and explicit FIFO slot policy.

    We deliberately do not use simpy.Resource: its deferred release/request
    events can change the order of equal-time events. SimPy Timeout callbacks
    schedule each completion in FIFO insertion order. The declared model
    dispatches waiting operations before notifying successors on release.
    """
    import simpy
    arrivals=tuple(arrivals)
    validate_inputs(p,arrivals)
    env=simpy.Environment()
    ops=[]
    completion=[None]*len(arrivals)
    capacities={("cpu",i):c for i,c in enumerate(k.CORES)}
    capacities.update({("link",i):1 for i in range(len(k.PAIRS))})
    free=capacities.copy()
    queues={key:deque() for key in capacities}

    def later(delay, callback):
        event=env.timeout(delay)
        event.callbacks.append(lambda _:callback())

    def start_next(key):
        queue=queues[key]
        while free[key] and queue:
            duration, op, callback=queue.popleft()
            free[key]-=1
            op.started=env.now
            def finish(key=key,op=op,callback=callback):
                op.finished=env.now
                free[key]+=1
                start_next(key)
                callback()
            later(duration,finish)

    def submit(key, duration, identity, callback):
        op=Operation(identity[0],key[0],key[1],*identity[1:],env.now,-1,-1)
        ops.append(op)
        queues[key].append((duration,op,callback))
        start_next(key)

    def launch(r):
        dependencies={u:set(v for v,_ in p.incoming[u]) for u in p.order}
        unfinished=set(p.order)

        def start(u):
            def end():
                unfinished.remove(u)
                if not unfinished:
                    completion[r]=env.now
                for v,route in p.outgoing[u]:
                    forward(u,v,route,0)
            submit(("cpu",p.placement[u]),p.cpu[u],(r,u,-1,-1),end)

        def delivered(u,v):
            dependencies[v].remove(u)
            if not dependencies[v]:
                start(v)

        def forward(u,v,route,i):
            if i==len(route):
                delivered(u,v)
                return
            link,duration,prop=route[i]
            submit(("link",link),duration,(r,v,u,i),
                   lambda:later(prop,lambda:forward(u,v,route,i+1)))

        for u in p.order:
            if not dependencies[u]:
                start(u)

    for r,a in enumerate(arrivals):
        later(a,lambda r=r:launch(r))
    env.run()
    if any(x is None for x in completion):
        raise RuntimeError("incomplete SimPy requests")
    return Result(arrivals,tuple(completion),ops)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def audit(p,result):
    """Conservation, capacity and exact FIFO waiting-area checks."""
    n=len(result.arrivals)
    check(all(x>0 for x in result.latencies),"nonpositive latency")
    keys=[o.key for o in result.operations]
    check(len(keys)==len(set(keys)),"duplicate operation identity")
    expected_cpu=n*sum(p.cpu)
    expected_net=n*sum(d for _,_,route in p.edges for _,d,_ in route)
    check(sum(o.finished-o.started for o in result.operations if o.kind=="cpu")==expected_cpu,
          "CPU work not conserved")
    check(sum(o.finished-o.started for o in result.operations if o.kind=="link")==expected_net,
          "link work not conserved")
    expected_count=n*(len(p.cpu)+sum(len(r) for _,_,r in p.edges))
    check(len(keys)==expected_count,"operation count mismatch")
    for op in result.operations:
        check(result.arrivals[op.request]<=op.submitted<=op.started<=op.finished<=result.completion[op.request],
              "invalid operation timestamps")
    # Half-open intervals: concurrent releases/starts at the same tick have zero duration.
    for row in resources(result):
        check(0<=row["utilization"]<=1,"capacity utilization")
        check(row["peak_active"]<=row["capacity"],"capacity exceeded")


def compare(p, arrivals, *, legacy=True):
    a=instrumented(p,arrivals)
    b=simpy_reference(p,arrivals)
    audit(p,a)
    audit(p,b)
    check(a.completion==b.completion,
          f"per-request completion mismatch: {a.completion} != {b.completion}")
    aa={o.key:(o.submitted,o.started,o.finished) for o in a.operations}
    bb={o.key:(o.submitted,o.started,o.finished) for o in b.operations}
    if aa!=bb:
        key=next(key for key in sorted(set(aa)|set(bb)) if aa.get(key)!=bb.get(key))
        raise RuntimeError(f"operation mismatch {key}: {aa.get(key)} != {bb.get(key)}")
    if legacy:
        delta=arrivals[1]-arrivals[0] if len(arrivals)>1 else 1
        check(tuple(arrivals)==tuple(i*delta for i in range(len(arrivals))),
              "legacy comparison requires periodic arrivals")
        check(a.total==k.simulate(p,len(arrivals),delta),"legacy objective mismatch")
    return a


def quantile(values,q):
    """Nearest rank empirical quantile (no interpolation)."""
    return sorted(values)[max(0,ceil(q*len(values))-1)] if values else 0


def intervals_stats(intervals):
    changes=defaultdict(int)
    for a,b in intervals:
        if b>a:
            changes[a]+=1
            changes[b]-=1
    previous=0
    count=peak=area=0
    for time,delta in sorted(changes.items()):
        area+=count*(time-previous)
        count+=delta
        check(count>=0,"negative occupancy")
        peak=max(peak,count)
        previous=time
    check(count==0,"undrained resource")
    return area,peak


def resources(result):
    buckets=defaultdict(list)
    for op in result.operations:
        buckets[op.kind,op.resource].append(op)
    capacities=[("cpu",i,c,k.DEVICES[i]) for i,c in enumerate(k.CORES)]
    capacities += [("link",i,1,f"{k.DEVICES[u]} <-> {k.DEVICES[v]}")
                   for i,(u,v) in enumerate(k.PAIRS)]
    rows=[]
    for kind,i,cap,name in capacities:
        ops=buckets[kind,i]
        busy,peak=intervals_stats((o.started,o.finished) for o in ops)
        area,peak_q=intervals_stats((o.submitted,o.started) for o in ops)
        waits=[o.wait for o in ops]
        check(area==sum(waits),"queue area does not equal total waiting")
        check(peak<=cap,"capacity exceeded")
        rows.append(dict(kind=kind,resource=i,name=name,capacity=cap,
            operations=len(ops),busy_slot_ticks=busy,horizon_ticks=result.horizon,
            utilization=busy/(cap*result.horizon),peak_active=peak,
            wait_total_ticks=area,wait_mean_ticks=mean(waits) if waits else 0,
            wait_p95_ticks=quantile(waits,.95),wait_max_ticks=max(waits,default=0),
            queued_operations=sum(x>0 for x in waits),
            mean_queue_length=area/result.horizon,peak_queue_length=peak_q))
    return rows


def payload(w,p):
    """Logical cross-device payload and hop-weighted payload, no packet model."""
    where={u:d for g,d in zip(p.groups,p.placement) for u in g}
    logical=Fraction(0)
    hop_weighted=Fraction(0)
    for u,v,mbit in w.edges:
        a,b=where[u],where[v]
        if a!=b:
            logical+=mbit
            hop_weighted+=mbit*(2 if min(a,b)<4 and max(a,b)==5 else 1)
    return logical,hop_weighted


def summary(w,p,result):
    ls=result.latencies
    cpu=[o for o in result.operations if o.kind=="cpu"]
    net=[o for o in result.operations if o.kind=="link"]
    logical,hop=payload(w,p)
    rs=resources(result)
    return dict(services=len(p.groups),requests=len(ls),sum_latency_ticks=sum(ls),
        mean_latency_ticks=mean(ls),p50_latency_ticks=quantile(ls,.5),
        p95_latency_ticks=quantile(ls,.95),max_latency_ticks=max(ls),
        makespan_ticks=result.horizon,throughput_requests_s=len(ls)*1e6/result.horizon,
        cpu_wait_total_ticks=sum(o.wait for o in cpu),
        link_wait_total_ticks=sum(o.wait for o in net),
        cpu_busy_ticks=sum(o.finished-o.started for o in cpu),
        link_busy_ticks=sum(o.finished-o.started for o in net),
        peak_cpu_utilization=max(r["utilization"] for r in rs if r["kind"]=="cpu"),
        peak_link_utilization=max(r["utilization"] for r in rs if r["kind"]=="link"),
        cross_device_mbit_per_request=float(logical),
        link_hop_mbit_per_request=float(hop),
        cross_device_mbit_batch=float(logical*len(ls)),
        link_hop_mbit_batch=float(hop*len(ls)))


def fixture(cpu,placement,edges):
    """Small independent analytical examples, not KIOS records."""
    n=len(cpu)
    incoming=[[] for _ in cpu];outgoing=[[] for _ in cpu]
    for u,v,r in edges:
        incoming[v].append((u,r));outgoing[u].append((v,r))
    return ref.Plan(tuple((u,) for u in range(n)),tuple(placement),tuple(cpu),
        tuple(map(tuple,incoming)),tuple(map(tuple,outgoing)),tuple(range(n)),
        ((),)*n,((),)*n,tuple(edges))


def self_test():
    cases=[
        ("single",fixture([10],[0],[]),(0,),(10,)),
        ("two_slots_fifo",fixture([10],[0],[]),(0,0,0,0),(10,10,20,20)),
        ("periodic_tie",fixture([10],[0],[]),(0,5,10,15),(10,15,20,25)),
        ("chain",fixture([10,20],[0,1],[(0,1,((0,5,0),))]),(0,),(35,)),
        ("fork_join",fixture([2,7,11,3],[0,1,2,3],
            [(0,1,()),(0,2,()),(1,3,()),(2,3,())]),(0,),(16,)),
        ("half_duplex",fixture([1,1,1,1],[0,1,1,0],
            [(0,1,((0,5,0),)),(2,3,((0,5,0),))]),(0,),(12,)),
        ("two_hops_prop",fixture([2,3],[0,5],[(0,1,((0,4,1),(10,6,2)))]),(0,),(18,)),
    ]
    for name,p,arrivals,expected in cases:
        r=compare(p,arrivals)
        check(r.completion==expected,f"{name}: {r.completion} != {expected}")
    return [name for name,_,_,_ in cases]

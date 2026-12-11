"""KIOS latency-focused adaptation; source: DOI 10.5281/zenodo.10978009.

Six devices, Table IV C1/C2/C3 capabilities and reserved core counts.
Original task costs, no fitted speed ratios. Exact quantized finite-batch DES.
"""
import ast,hashlib,io,random,zipfile
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from heapq import heapify,heappop,heappush
from math import lcm
from xml.etree import ElementTree as ET
from certified import exact as ref
from study.model import topology_order

SHA256="565182bc20f67c2777638dc73b9309b0b6f3d3e4d2d5fe13eb6e675b69c5dafc"
DEVICES=("Raspberry Pi 3","Odroid XU4","Jetson TX2","Jetson Xavier NX","Mi Notebook Pro","HPE DL580 Gen10")
CORES=(2,2,2,2,4,6)
MEM_GIB=(F(".95"),F("1"),F("2"),F("2"),F("3"),F("4"))
STORAGE_GIB=(F("1"),F("1.5"),F("2"),F("2.5"),F("5"),F("10"))
CAPS={
    "C1":((0,1,5),(0,1,5),(0,2,3,4),(0,2,3,4),(0,6,7),(0,8,9)),
    "C2":((0,5),(0,1),(0,3),(0,2,4),(0,6,7),(0,8,9)),
    "C3":((0,1,2,3,4,5),)*4+((0,6,7),(0,8,9))}
HEAD=("TaskID","ParentTasks",*(f"Latency{x} (ms)" for x in ("Edge1","Edge2","Edge3","Edge4","Hub","Cloud")),
      *(f"Power{x} (W)" for x in ("Edge1","Edge2","Edge3","Edge4","Hub","Cloud")),
      "Memory (Mbit)","Storage (Mbit)","OutputData (Mbit)","Capability","IsExitTask","ReliabilityThreshold")
NS={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
# Undirected physical channel, one shared serialization resource per pair.
PAIRS=tuple((i,j) for i in range(4) for j in range(i+1,5))+((4,5),)
LINK={p:i for i,p in enumerate(PAIRS)}
def gib_mbit(x):return x*2**30*8/10**6
def ceildiv(a,b):return -(-a//b)

@dataclass(frozen=True)
class Workflow:
    name:str
    latency:tuple
    memory:tuple
    storage:tuple
    output:tuple
    capability:tuple
    parents:tuple
    exits:tuple
    sha256:str
    @property
    def n(self):return len(self.latency)
    @property
    def edges(self):return tuple((u,v,self.output[u]) for v,ps in enumerate(self.parents) for u in ps)

def cells(data):
    """Read original numeric/string values from single-sheet XLSX, no formula evaluation."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        strings=[]
        if "xl/sharedStrings.xml" in z.namelist():
            root=ET.fromstring(z.read("xl/sharedStrings.xml"))
            strings=["".join(t.text or "" for t in si.findall(".//s:t",NS)) for si in root.findall("s:si",NS)]
        root=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        out=[]
        for row in root.findall(".//s:sheetData/s:row",NS):
            values={}
            for c in row.findall("s:c",NS):
                col=0
                for ch in c.attrib["r"]:
                    if not ch.isalpha():break
                    col=col*26+ord(ch.upper())-64
                if c.find("s:f",NS) is not None:raise ValueError("unexpected formula")
                t=c.get("t");v=c.find("s:v",NS)
                if t=="inlineStr":value="".join(x.text or "" for x in c.findall(".//s:t",NS))
                elif t=="s":value=strings[int(v.text)]
                elif v is not None:value=v.text
                else:continue
                values[col]=value
            if values:out.append(tuple(values.get(i) for i in range(1,len(HEAD)+1)))
        return out

def load(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError("KIOS ZIP hash mismatch")
    result=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for size in (10,20,30,40,50):
            for instance in range(1,6):
                name=f"{size}_{instance}";data=z.read("SyntheticWorkflows/"+name+".xlsx")
                rows=cells(data)
                if rows[0]!=HEAD or len(rows)!=size+1:raise ValueError("schema mismatch "+name)
                lat=[];mem=[];store=[];out=[];caps=[];parents=[];exits=[]
                for i,r in enumerate(rows[1:],1):
                    if int(r[0])!=i:raise ValueError("task IDs")
                    ps=ast.literal_eval(r[1])
                    if not isinstance(ps,list) or any(type(p)!=int for p in ps):raise ValueError("parents")
                    if ps==[0]:ps=[]
                    if len(set(ps))!=len(ps) or any(not 1<=p<=size for p in ps):raise ValueError("invalid parents")
                    durations=tuple(F(x) for x in r[2:8])
                    if min(durations)<=0:raise ValueError("nonpositive latency")
                    lat.append(durations);mem.append(F(r[14]));store.append(F(r[15]));out.append(F(r[16]))
                    caps.append(int(r[17]));exits.append(int(r[18]));parents.append(tuple(p-1 for p in ps))
                w=Workflow(name,tuple(lat),tuple(mem),tuple(store),tuple(out),tuple(caps),tuple(parents),tuple(exits),hashlib.sha256(data).hexdigest())
                if min(w.memory)<=0 or min(w.storage)<=0 or min(w.output)<0 or not set(w.capability)<=set(range(10)):raise ValueError("task attributes")
                topology_order(w.n,w.edges)
                actual_exits=set(range(w.n))-{u for u,v,d in w.edges}
                # Known anomaly in the pinned original: task 14 of 20_3 has flag 8
                # despite having children. Preserve source flags; completion is
                # derived from DAG sinks in simulate() and bounds, not this column.
                discrepancies=[(u+1,e,int(u in actual_exits))
                               for u,e in enumerate(w.exits) if e!=int(u in actual_exits)]
                expected=[(14,8,0)] if name=="20_3" else []
                if discrepancies!=expected:raise ValueError(f"unexpected exit flags: {name} {discrepancies}")
                result.append(w)
    return result

def eligibility(w,g,config):
    required={w.capability[u] for u in g}
    memory=sum(w.memory[u] for u in g);storage=sum(w.storage[u] for u in g)
    return tuple(k for k in range(6) if required<=set(CAPS[config][k])
                 and memory<=gib_mbit(MEM_GIB[k]) and storage<=gib_mbit(STORAGE_GIB[k]))

def rate(a,b,profile):
    if a<4 and b<4:lo,hi=6,9
    elif a<4 and b==4:lo,hi=9,13
    elif a==4 and b<4:lo,hi=7,10
    elif a==4 and b==5:lo,hi=10,15
    elif a==5 and b==4:lo,hi=16,24
    else:raise ValueError((a,b))
    return F(lo+hi,2) if profile=="midpoint" else F(lo)
def route(a,b,mbit,profile):
    if a==b:return ()
    pairs=[(a,b)] if not (min(a,b)<4 and max(a,b)==5) else [(a,4),(4,b)]
    return tuple((LINK[tuple(sorted((u,v)))],ref.ticks(1000*mbit/rate(u,v,profile)),0) for u,v in pairs)

def pool(w,config,profile,cap,seed,*,grouping=True):
    order=topology_order(w.n,w.edges)
    inc=[[] for _ in order];out=[[] for _ in order]
    for u,v,d in w.edges:inc[v].append(u);out[u].append((v,d))
    eligible=lru_cache(None)(lambda g:eligibility(w,g,config))
    transfer=lru_cache(None)(lambda a,b,d:route(a,b,d,profile))
    def partition(limit,threshold):
        seen=set();groups=[]
        for u in order:
            if u in seen:continue
            g=(u,);seen.add(u)
            while len(g)<limit and len(out[g[-1]])==1:
                v,d=out[g[-1]][0]
                if v in seen or len(inc[v])!=1 or d<threshold or not eligible(g+(v,)):break
                g=g+(v,);seen.add(v)
            groups.append(g)
        return tuple(groups)
    def contract(groups):
        idx={u:i for i,g in enumerate(groups) for u in g};arcs={}
        for u,v,d in w.edges:
            a,b=idx[u],idx[v]
            if a!=b:arcs[a,b]=arcs.get((a,b),F(0))+d
        edges=tuple((a,b,d) for (a,b),d in sorted(arcs.items()))
        order=tuple(topology_order(len(groups),edges))
        ins=[[] for _ in groups];outs=[[] for _ in groups]
        for u,v,d in edges:ins[v].append((u,d));outs[u].append((v,d))
        valid=tuple(eligible(g) for g in groups)
        cpu=tuple(tuple(ref.ticks(sum(w.latency[u][k] for u in g)) for k in range(6)) for g in groups)
        return order,ins,outs,valid,cpu
    def placement(data,policy):
        order,ins,outs,valid,cpu=data;where={};finish={};load=[0]*6
        for u in order:
            if not valid[u]:return None
            def end(k):return max((finish[v]+ref.route_time(transfer(where[v],k,d)) for v,d in ins[u]),default=0)+cpu[u][k]
            if policy=="edge":k=min(valid[u])
            elif policy=="cloud":k=max(valid[u])
            elif policy=="fastest":k=min(valid[u],key=lambda k:(cpu[u][k],k))
            else:k=min(valid[u],key=lambda k:(end(k)+(F(load[k],CORES[k]) if policy=="load" else 0),k))
            where[u]=k;finish[u]=end(k);load[k]+=cpu[u][k]
        return tuple(where[u] for u in range(len(valid)))
    partitions={}
    for limit in ((1,2,3,4,6) if grouping else (1,)):
        for threshold in (0,40,80,160):
            g=partition(limit,threshold)
            if g not in partitions:partitions[g]=contract(g)
    plans=[];seen=set();seeds=[]
    def add(g,data,where):
        if (g,where) in seen:return
        order,ins,outs,valid,cpu=data
        assert all(k in valid[u] for u,k in enumerate(where))
        seen.add((g,where))
        incoming=tuple(tuple((v,transfer(where[v],where[u],d)) for v,d in rr) for u,rr in enumerate(ins))
        outgoing=tuple(tuple((v,transfer(where[u],where[v],d)) for v,d in rr) for u,rr in enumerate(outs))
        edges=tuple((u,v,r) for u,rr in enumerate(outgoing) for v,r in rr)
        empty=((),)*len(g)
        plans.append(ref.Plan(g,where,tuple(cpu[u][k] for u,k in enumerate(where)),incoming,outgoing,order,empty,empty,edges))
    for g,data in partitions.items():
        for policy in ("latency","load","fastest","edge","cloud"):
            where=placement(data,policy)
            if where is not None:
                seeds.append((g,data,where))
                if len(plans)<cap:add(g,data,where)
    if not seeds:raise ValueError("no feasible singleton placement "+w.name+" "+config)
    rng=random.Random(seed);attempts=0
    while len(plans)<cap and attempts<cap*30:
        attempts+=1
        g,data,where=rng.choice(seeds);where=list(where)
        for u in rng.sample(range(len(g)),min(len(g),rng.choice((1,2,3)))):
            valid=[k for k in data[3][u] if k!=where[u]]
            if valid:where[u]=rng.choice(valid)
        add(g,data,tuple(where))
    return plans,len(partitions),attempts

def simulate(p,n,delta):
    e=ref.Engine();cpu=[ref.Resource(e,k) for k in CORES];net=[ref.Resource(e,1) for _ in PAIRS];lat=[]
    def send(r,done):
        def hop(i):
            if i==len(r):done();return
            k,t,prop=r[i]
            net[k].request(t,lambda:e.at(e.now+prop,lambda:hop(i+1)))
        hop(0)
    def launch(a):
        remaining=[len(x) or 1 for x in p.incoming];sinks=[sum(not x for x in p.outgoing)]
        def complete():
            sinks[0]-=1
            if sinks[0]==0:lat.append(e.now-a)
        def ready(u):
            remaining[u]-=1
            if remaining[u]==0:
                def done():
                    if not p.outgoing[u]:complete()
                    for v,r in p.outgoing[u]:send(r,lambda v=v:ready(v))
                cpu[p.placement[u]].request(p.cpu[u],done)
        for u in p.order:
            if not p.incoming[u]:ready(u)
    for i in range(n):
        a=i*delta;e.at(a,lambda a=a:launch(a))
    e.run()
    assert len(lat)==n and min(lat)>0
    return sum(lat)

class Bound:
    def __init__(self,p,n,delta):
        self.p=p;self.n=n;self.m=lcm(*CORES);self.delta=delta*self.m
        start={};end={}
        for u in p.order:
            start[u]=max((end[v]+ref.route_time(r) for v,r in p.incoming[u]),default=0)
            end[u]=start[u]+p.cpu[u]
        self.start=start;self.cp=max(end[u] for u in p.order if not p.outgoing[u])*self.m
        self.rs=None
    def demands(self):
        if self.rs is None:
            p=self.p;m=self.m
            by=[[] for _ in CORES]
            for u in p.order:by[p.placement[u]].append(u)
            rs=[(sum(p.cpu[u] for u in us)*(m//CORES[k]),tuple(us)) for k,us in enumerate(by) if us]
            net=[0]*len(PAIRS)
            for _,_,r in p.edges:
                for k,t,_ in r:net[k]+=t
            rs.extend((d*m,()) for d in net if d)
            self.rs=rs
        return self.rs
    def value(self,level):
        n,m,cp,delta=self.n,self.m,self.cp,self.delta
        if level==1:return ceildiv(cp*n,m)
        rs=self.demands()
        if level==2:return ceildiv(max([cp*n]+[n*d+n*(n-1)//2*max(d-delta,0) for d,_ in rs]),m)
        offsets=[0]*len(rs)
        if level==4:
            tail={};p=self.p
            for u in reversed(p.order):
                tail[u]=max((ref.route_time(r)+p.cpu[v]+tail[v] for v,r in p.outgoing[u]),default=0)
            offsets=[(min(self.start[u] for u in us)+min(tail[u] for u in us))*m if us else 0 for _,us in rs]
        elif level!=3:raise ValueError(level)
        terms=[(d+a,max(d-delta,0)) for (d,_),a in zip(rs,offsets)]
        return ceildiv(sum(max([cp]+[base+i*slope for base,slope in terms]) for i in range(n)),m)

def rational_bounds(p,n,delta):
    """Separate Fraction implementation for differential auditing."""
    start={};end={};tail={}
    for u in p.order:
        start[u]=max((end[v]+ref.route_time(r) for v,r in p.incoming[u]),default=0)
        end[u]=start[u]+p.cpu[u]
    for u in reversed(p.order):
        tail[u]=max((ref.route_time(r)+p.cpu[v]+tail[v] for v,r in p.outgoing[u]),default=0)
    cp=max(end[u] for u in p.order if not p.outgoing[u]);rs=[]
    for k,c in enumerate(CORES):
        us=[u for u in p.order if p.placement[u]==k]
        if us:rs.append((F(sum(p.cpu[u] for u in us),c),min(start[u] for u in us),min(tail[u] for u in us)))
    net=[0]*len(PAIRS)
    for _,_,r in p.edges:
        for k,t,_ in r:net[k]+=t
    rs.extend((F(d),0,0) for d in net if d)
    basic=max([cp*n]+[n*d+F(n*(n-1),2)*max(d-delta,0) for d,_,_ in rs])
    ordered=sum(max([cp]+[d+i*max(d-delta,0) for d,_,_ in rs]) for i in range(n))
    offset=sum(max([cp]+[a+b+d+i*max(d-delta,0) for d,a,b in rs]) for i in range(n))
    from math import ceil
    return tuple(map(ceil,(cp*n,basic,ordered,offset)))

def search(plans,n,delta,method):
    if method=="exhaustive":
        values=[simulate(p,n,delta) for p in plans];i=min(range(len(plans)),key=values.__getitem__)
        return (i,values[i],values[i],len(plans)),(0,0,0,0)
    states=[Bound(p,n,delta) for p in plans]
    if method=="eager":
        q=ref.search_precomputed([st.value(4) for st in states],lambda i:simulate(plans[i],n,delta))
        return q,(len(plans),0,0,len(plans))
    if method!="progressive":raise ValueError(method)
    heap=[(st.value(1),i,1) for i,st in enumerate(states)]
    heapify(heap);counts=[len(plans),0,0,0];upper=None;chosen=None;evaluated=0
    while heap:
        lb,i,level=heap[0]
        if upper is not None and lb>=upper:return (chosen,upper,upper,evaluated),tuple(counts)
        heappop(heap)
        if level<4:
            v=states[i].value(level+1);assert v>=lb
            counts[level]+=1;heappush(heap,(v,i,level+1))
        else:
            v=simulate(plans[i],n,delta);evaluated+=1
            if upper is None or v<upper:upper=v;chosen=i
    return (chosen,upper,upper,evaluated),tuple(counts)

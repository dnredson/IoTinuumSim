"""Pinned WfInstances acquisition and conservative, auditable WfFormat adapter."""
import argparse,csv,hashlib,json,math
from pathlib import Path
from urllib.request import urlopen,Request
from dataclasses import replace
from study.model import Scenario,topology_order
from certified import optimized as opt

MANIFEST=Path(__file__).with_name("external_manifest.json")
def digest(data):return hashlib.sha256(data).hexdigest()
def fetch(url,path,verify):
    if path.exists():
        data=path.read_bytes()
        if verify(data):return data
        raise ValueError(f"cached file checksum mismatch: {path}")
    with urlopen(Request(url,headers={"User-Agent":"IoTinuumSim reproducibility research"}),timeout=90) as r:
        data=r.read()
    if not verify(data):raise ValueError(f"source checksum mismatch: {url}")
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    return data
def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def positive(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>0
def unique(rows):
    out={}
    for row in rows:
        k=row["id"]
        if k in out:raise ValueError("duplicate identifier")
        out[k]=row
    return out

def import_wf(z,group):
    """Reference-runtime demand, measured RSS, original full DAG, no imputation."""
    if z.get("schemaVersion") not in ("1.5","1.6"):raise ValueError("unsupported schema")
    w=z["workflow"];spec=w["specification"];ex=w["execution"]
    tasks=unique(spec["tasks"]);execs=unique(ex["tasks"]);files=unique(spec["files"])
    ids=list(tasks);n=len(ids);idx={v:i for i,v in enumerate(ids)}
    if not 6<=n<=128:raise ValueError("task count outside 6..128")
    if set(execs)!=set(tasks):raise ValueError("execution/specification ID mismatch")
    parents=set();children=set();producers={}
    for t in tasks.values():
        for p in t["parents"]:parents.add((p,t["id"]))
        for c in t["children"]:children.add((t["id"],c))
        for k in t["outputFiles"]:
            producers.setdefault(k,set()).add(t["id"])
        for k in t["inputFiles"]+t["outputFiles"]:
            b=files[k]["sizeInBytes"]
            if not isinstance(b,int) or isinstance(b,bool) or b<0:raise ValueError("invalid file bytes")
    if parents!=children:raise ValueError("inconsistent parent/child arcs")
    for t in tasks.values():
        for k in t["inputFiles"]:
            ps=producers.get(k,set())-{t["id"]}
            if len(ps)>1:raise ValueError("ambiguous file producer")
            if any((p,t["id"]) not in parents for p in ps):
                raise ValueError("internal file dependency not a direct DAG edge")
    work=[];mem=[];unknown_cores=0
    for k in ids:
        e=execs[k]
        if not positive(e.get("runtimeInSeconds")):raise ValueError("missing/nonpositive runtime")
        if not positive(e.get("memoryInBytes")):raise ValueError("missing/nonpositive RSS")
        if "coreCount" not in e:unknown_cores+=1
        elif e["coreCount"]!=1:raise ValueError("declared non-single-core task")
        # One abstract slot, nominal Cloud speed=1600 units/s reproduces
        # observed runtime before invocation overhead, not measured hardware speed.
        work.append(1600*e["runtimeInSeconds"])
        mem.append(math.ceil(e["memoryInBytes"]/1_000_000))
    if max(mem)>4096:raise ValueError("task RSS exceeds largest modeled service capacity")
    edges=[];zero=0
    for a,b in sorted(parents):
        shared=set(tasks[a]["outputFiles"])&set(tasks[b]["inputFiles"])
        payload=sum(files[k]["sizeInBytes"] for k in shared)
        zero+=payload==0
        edges.append((idx[a],idx[b],payload/1_000_000))
    topology_order(n,edges)
    # External files are assumed pre-staged, outputs retained; zero-payload
    # ingress/egress control transfers still incur modeled propagation.
    s=Scenario(group,"external",tuple(work),tuple(mem),tuple(edges),1.,20.,
               source_mb=0.,result_mb=0.)
    return s,dict(tasks=n,edges=len(edges),zero_payload_edges=zero,
                  unknown_core_count_tasks=unknown_cores,
                  total_runtime_s=sum(execs[k]["runtimeInSeconds"] for k in ids),
                  max_rss_mb=max(mem),edge_payload_mb=sum(d for _,_,d in edges))

def acquire(cache,download_kios=True):
    m=json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows=[];accepted=[]
    for i,entry in enumerate(m["files"]):
        path=entry["path"]
        url=f"https://raw.githubusercontent.com/wfcommons/WfInstances/{m['commit']}/{path}"
        row=dict(source="WfInstances",commit=m["commit"],family=entry["family"],
                 path=path,url=url,git_blob_sha1=entry["git_blob_sha1"])
        # Retrieval failures are blockers, not exclusions; fail closed.
        data=fetch(url,cache/"wfinstances"/path,
                   lambda b:len(b)==entry["bytes"] and git_blob(b)==entry["git_blob_sha1"])
        row["sha256"]=digest(data)
        try:
            s,details=import_wf(json.loads(data),i)
            row.update(status="accepted",reason="",**details)
            accepted.append((row,s))
        except (ValueError,KeyError,TypeError,IndexError,OverflowError) as e:
            row.update(status="excluded",reason=str(e))
        rows.append(row)
    kios=None
    if download_kios:
        k=m["kios"]
        p=cache/"kios"/"SyntheticWorkflows.zip"
        data=fetch(k["url"],p,lambda b:hashlib.md5(b).hexdigest()==k["md5"])
        kios=dict(**k,sha256=digest(data),bytes=len(data),status="downloaded_pending_schema_review")
    return rows,accepted,kios

def write_csv(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    if not fields:raise ValueError("no rows")
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

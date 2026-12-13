"""Shared read-only helpers for the WGRS student exercises."""
import argparse,csv,hashlib,io,json,subprocess,zipfile
from collections import defaultdict
from pathlib import Path
from statistics import median,mean
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

KEY=("workflow","functions","config","network","interval_ratio","interval_ticks","batch")
def key(r):return tuple(r[k] for k in KEY)
def group(rows,fn):
    out=defaultdict(list)
    for r in rows:out[fn(r)].append(r)
    return out
def read(path,name):
    path=Path(path)
    if path.is_dir():
        matches=list(path.rglob(name))
        if len(matches)!=1:raise ValueError(f"{path}: expected one {name}, got {len(matches)}")
        return matches[0].read_text(encoding="utf-8-sig")
    with zipfile.ZipFile(path) as z:
        names=[n for n in z.namelist() if n.replace("\\","/").rsplit("/",1)[-1]==name]
        if len(names)!=1:raise ValueError(f"{path}: expected one {name}, got {len(names)}")
        return z.read(names[0]).decode("utf-8-sig")
def rows(path,name):return list(csv.DictReader(io.StringIO(read(path,name))))
def write(path,rr):
    if not rr:raise ValueError(f"No rows for {path}")
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
def outdir(path):
    path=Path(path)
    if path.exists() and any(path.iterdir()):raise ValueError("Use an empty output directory")
    path.mkdir(parents=True,exist_ok=True);return path
def git():
    snapshot=Path(__file__).resolve().parent.parent/"STUDENT_SOURCE_COMMIT.txt"
    if snapshot.is_file():return snapshot.read_text(encoding="utf-8").strip()
    return subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
def provenance(out,**sources):
    result={"analysis_commit":git(),"sources":{}}
    for name,path in sources.items():
        p=Path(path);r=json.loads(read(p,"report.json"))
        result["sources"][name]={"run_commit":r.get("commit"),"cap":r.get("cap"),
            "quick":r.get("quick"),"archive_sha256":hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None,
            "input_name":p.name}
    (out/"provenance.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
def parser(desc):
    p=argparse.ArgumentParser(description=desc)
    p.add_argument("--results",type=Path,required=True,help="Original result ZIP or extracted directory")
    p.add_argument("--out",type=Path,required=True)
    return p
def save(fig,out,name):
    fig.tight_layout();fig.savefig(out/name,dpi=180);plt.close(fig)
def reproduce_e1(workflows,archive,out):
    from types import SimpleNamespace
    from certified import kios as k
    from certified.gate_e import e1
    out=outdir(out);ws=[w for w in k.load(archive) if w.name in workflows]
    assert {w.name for w in ws}==set(workflows)
    result=e1(ws,SimpleNamespace(out=out,quick=False,timing_reps=3),128)
    (out/"report.json").write_text(json.dumps(dict(commit=git(),cap=128,quick=False,
        purpose="student_subset_reproduction",source_sha256=k.SHA256,workflows=workflows,
        timing_reps=3,e1=result),indent=2),encoding="utf-8")

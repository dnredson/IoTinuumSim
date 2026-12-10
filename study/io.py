import csv, json, platform, subprocess, sys
from pathlib import Path
from statistics import mean
from collections import defaultdict

def write_csv(path,rows):
    if not rows: raise ValueError("empty table")
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def manifest(out,args):
    import sklearn, numpy, matplotlib
    try: commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    except Exception: commit="unknown"
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(dict(
        purpose="exploratory_pilot_not_final",model="dag_des_v2",commit=commit,
        python=platform.python_version(),sklearn=sklearn.__version__,
        numpy=numpy.__version__,matplotlib=matplotlib.__version__,
        arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()}),
        indent=2),encoding="utf-8")

def plot_summary(rows,label,metric,path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    buckets=defaultdict(list)
    for r in rows:
        if r[metric] is not None: buckets[r[label]].append(r[metric])
    fig,ax=plt.subplots(figsize=(9,4))
    ax.bar(list(buckets),[mean(v) for v in buckets.values()])
    ax.set_ylabel(metric);ax.tick_params(axis="x",rotation=20)
    ax.set_title("Exploratory pilot — descriptive means")
    fig.tight_layout();fig.savefig(path,dpi=150);plt.close(fig)

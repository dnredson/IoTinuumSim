"""Teaching figures from the original DAG and archived candidate assignments.

No new optimization or simulation. All original node IDs are shown as F1...Fn
(the archived Python IDs are zero-based). Contracted edges are deduplicated.
"""
from students.common import *
from matplotlib.patches import FancyBboxPatch,Patch
from certified import kios as k
from study.model import topology_order

COLORS=("#b3d9ef","#f7ca88","#b8dec2","#d4c3ef","#f2b5b5","#b9c3cf")
DEVICES=("Pi 3","Odroid XU4","Jetson TX2","Xavier NX","Notebook","Cloud")
def layout(n,edges):
    parents=[[] for _ in range(n)]
    for u,v in edges:parents[v].append(u)
    order=topology_order(n,[(u,v,0) for u,v in edges])
    level={}
    for v in order:level[v]=max((level[u]+1 for u in parents[v]),default=0)
    layers=defaultdict(list)
    for v in order:layers[level[v]].append(v)
    return {v:(d,-(i-(len(vs)-1)/2)*1.25) for d,vs in layers.items() for i,v in enumerate(vs)}
def draw(ax,labels,edges,devices,title):
    pos=layout(len(labels),edges)
    spacing=max(1.,max(s.count("\n")+1 for s in labels)/2)
    pos={v:(x,y*spacing) for v,(x,y) in pos.items()}
    for u,v in edges:
        x,y=pos[u];xx,yy=pos[v]
        ax.annotate("",xy=(xx-.34,yy),xytext=(x+.34,y),
            arrowprops=dict(arrowstyle="->",color="#666666",lw=.85,shrinkA=0,shrinkB=0))
    for i,label in enumerate(labels):
        x,y=pos[i];color="#eeeeee" if devices is None else COLORS[devices[i]]
        height=.84*max(1.,(label.count("\n")+1)/2)
        ax.add_patch(FancyBboxPatch((x-.34,y-height/2),.68,height,boxstyle="round,pad=0.025",
            facecolor=color,edgecolor="#555555",lw=.8,zorder=3))
        ax.text(x,y,label,ha="center",va="center",fontsize=8,zorder=4)
    ax.set_xlim(min(x for x,y in pos.values())-.6,max(x for x,y in pos.values())+.6)
    ax.set_ylim(min(y for x,y in pos.values())-.8*spacing,max(y for x,y in pos.values())+.8*spacing)
    ax.set_title(title,fontsize=12);ax.axis("off")
def original(w):
    return [f"F{i+1}" for i in range(w.n)],[(u,v) for u,v,d in w.edges]
def assigned(w,row):
    groups=json.loads(row["groups"]);devices=list(map(int,row["placement"].split("/")))
    assert len(groups)==len(devices) and sorted(u for g in groups for u in g)==list(range(w.n))
    assert all(d in k.eligibility(w,tuple(g),row["config"]) for g,d in zip(groups,devices))
    idx={u:i for i,g in enumerate(groups) for u in g}
    labels=["\n".join("F"+str(u+1) for u in g) for g in groups]
    edges=sorted({(idx[u],idx[v]) for u,v,d in w.edges if idx[u]!=idx[v]})
    return labels,edges,devices,[devices[idx[u]] for u in range(w.n)]
def legend(fig):
    fig.legend(handles=[Patch(facecolor=c,edgecolor="#555555",label=d) for c,d in zip(COLORS,DEVICES)],
               loc="lower center",ncol=3,fontsize=9)
def comparison(w,a,b,title,out,name,matched=False):
    al,ae,ad,am=assigned(w,a)
    bl,be,bd,bm=assigned(w,b)
    if matched:
        al,ae=original(w);ad=bm
    fig,axs=plt.subplots(2,1,figsize=(max(11,w.n*.42),max(10,2+2*max(s.count("\n")+1 for s in al+bl))))
    draw(axs[0],al,ae,ad,"Antes: funções separadas, mesma alocação" if matched else "Apenas alocação")
    draw(axs[1],bl,be,bd,"Depois: serviços agrupados" if matched else "Otimização conjunta")
    fig.suptitle(title);legend(fig)
    fig.tight_layout(rect=(0,.09,1,.94));fig.savefig(out/name,dpi=180);plt.close(fig)
def e1_figures(source,ws,out):
    candidates=rows(source,"e1_candidates.csv")
    by={(key(r),r["candidate"]):r for r in candidates if r["arm"]=="joint"}
    # One small graph with an observed gain and one loss (or tie), if present.
    pairs=[r for r in rows(source,"e1_matched.csv") if int(r["functions"])==10]
    examples=[]
    for kind,cond in (("melhora",lambda g:g>0),("piora",lambda g:g<0),("empate",lambda g:g==0)):
        rr=[]
        for r in pairs:
            a,b=int(r["grouped_ticks"]),int(r["same_placement_ungrouped_ticks"])
            gain=100*(b-a)/b
            if cond(gain):rr.append((abs(gain),r,gain))
        if not rr:continue
        _,r,gain=max(rr,key=lambda v:v[0])
        p=by[key(r),r["candidate"]];w=ws[r["workflow"]]
        comparison(w,p,p,f"{w.name} | agrupamento: {kind} ({gain:.3f}%)",out,
                   f"agrupamento_{kind}.png",matched=True)
        examples.append(dict(**r,groups=p["groups"],placement=p["placement"],gain_pct=gain,
            figure=f"agrupamento_{kind}.png"))
    if examples:write(out/"agrupamento_exemplos.csv",examples)
    contexts=rows(source,"e1_contexts.csv")
    times=group(rows(source,"e1_timing.csv"),lambda r:(key(r),r["arm"]))
    plans=group(candidates,lambda r:(key(r),r["arm"]))
    cases=[]
    # Select small, readable contexts; document exact identity and all metrics.
    for label,sign in (("melhora",1),("piora",-1)):
        possible=[]
        for r in contexts:
                a,b=int(r["placement_only_best_ticks"]),int(r["joint_best_ticks"])
            gain=100*(a-b)/a
            if gain*sign>0:possible.append((abs(gain),r,gain))
        if not possible:continue
        _,r,gain=min(possible,key=lambda v:(int(v[1]["functions"]),-v[0],key(v[1])));ctx=key(r);n=int(r["batch"])
        a,b=(min(plans[ctx,arm],key=lambda x:(int(x["actual_ticks"]),int(x["candidate"]))) for arm in ("placement_only","joint"))
        ta,tb=(median(float(t["total_ms"]) for t in times[ctx,arm]) for arm in ("placement_only","joint"))
        la,lb=int(a["actual_ticks"])/(1000*n),int(b["actual_ticks"])/(1000*n)
        comparison(ws[r["workflow"]],a,b,f"{r['workflow']} | ganho de latência: {gain:.2f}%",out,f"alocacao_{label}.png")
        cases.append(dict(**{k:r[k] for k in KEY},placement_candidate=a["candidate"],joint_candidate=b["candidate"],
            placement_latency_ms=la,joint_latency_ms=lb,placement_management_ms=ta,joint_management_ms=tb,
            gain_pct=gain,extra_management_ms=tb-ta,figure=f"alocacao_{label}.png"))
    if cases:write(out/"alocacao_exemplos.csv",cases)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True);p.add_argument("--results",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=("e1","e3"),default="e1")
    a=p.parse_args()
    for path in (a.archive,a.results):
        if not path.exists():p.error(f"Arquivo ausente: {path}. Consulte students/README.md.")
    ws={w.name:w for w in k.load(a.archive)};out=outdir(a.out)
    provenance(out,results=a.results)
    if a.mode=="e1":e1_figures(a.results,ws,out)
    else:
        r=rows(a.results,"test_contexts.csv")[0];w=ws[r["workflow"]]
        fig,ax=plt.subplots(figsize=(12,5));labels,edges=original(w)
        draw(ax,labels,edges,None,f"Workflow de teste {w.name} — DAG original")
        save(fig,out,"dag_teste.png")
    print("Figuras gravadas em",out)
if __name__=="__main__":main()

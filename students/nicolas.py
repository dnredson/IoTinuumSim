"""E1: paired comparison of decision cost and modeled latency."""
from students.common import *
WORKFLOWS=("10_1","30_1","50_1")
def analyze(source,out):
    out=outdir(out);provenance(out,e1=source)
    times=group(rows(source,"e1_timing.csv"),lambda r:(key(r),r["arm"]))
    contexts=rows(source,"e1_contexts.csv");rr=[]
    for r in contexts:
        ctx=key(r);n=int(r["batch"]);v={}
        for arm in ("fixed","group_fixed","placement_only","joint"):
            rs=times[ctx,arm]
            assert rs and len({x["trial"] for x in rs})==len(rs)
            best=int(r[arm+"_best_ticks"])
            assert all(int(x["actual_ticks"])==best for x in rs)
            v[arm]=(best/(1000*n),median(float(x["total_ms"]) for x in rs))
        la,ta=v["placement_only"];lj,tj=v["joint"]
        gain=100*(la-lj)/la;cost=tj-ta
        q=("gain" if lj<la else "loss" if lj>la else "tie")+"_"+("faster" if tj<ta else "slower" if tj>ta else "equal")
        rr.append(dict(**{k:r[k] for k in KEY},**{arm+"_"+field:val for arm,pair in v.items()
            for field,val in zip(("latency_ms","management_ms"),pair)},latency_gain_pct=gain,
            extra_management_ms=cost,quadrant=q,
            joint_preferred_h1=lj+tj<la+ta,joint_preferred_hbatch=lj+tj/n<la+ta/n,
            break_even_H=max(0,cost/(la-lj)) if la>lj else ""))
    write(out/"tradeoff.csv",rr)
    summary=[]
    for w,rs in sorted(group(rr,lambda r:r["workflow"]).items()):
        summary.append(dict(workflow=w,contexts=len(rs),wins=sum(r["latency_gain_pct"]>0 for r in rs),
            median_gain_pct=median(r["latency_gain_pct"] for r in rs),
            median_extra_management_ms=median(r["extra_management_ms"] for r in rs),
            preferred_h1=sum(r["joint_preferred_h1"] for r in rs),
            preferred_hbatch=sum(r["joint_preferred_hbatch"] for r in rs)))
    write(out/"by_workflow.csv",summary)
    fig,ax=plt.subplots(figsize=(8,5))
    for n,rs in sorted(group(rr,lambda r:int(r["functions"])).items()):
        ax.scatter([r["extra_management_ms"] for r in rs],[r["latency_gain_pct"] for r in rs],
            label=f"{n} funções",alpha=.7)
    ax.axhline(0,linewidth=.8,color="gray");ax.axvline(0,linewidth=.8,color="gray")
    ax.set(xlabel="Custo adicional da decisão (ms)",ylabel="Redução da latência (%)");ax.legend()
    save(fig,out,"tradeoff.png")
    print(f"{len(rr)} contextos; J=L+T favorece conjunta em {sum(r['joint_preferred_h1'] for r in rr)}")
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="mode",required=True)
    a=sub.add_parser("analyze");a.add_argument("--results",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("reproduce");a.add_argument("--archive",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.mode=="analyze":analyze(a.results,a.out)
    else:reproduce_e1(WORKFLOWS,a.archive,a.out)
if __name__=="__main__":main()

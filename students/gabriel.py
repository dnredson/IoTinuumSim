"""E1: isolate grouping at identical per-task device assignment."""
from students.common import *
from collections import Counter

WORKFLOWS=("10_1","30_1")
def analyze(source,out):
    out=outdir(out);provenance(out,e1=source)
    pairs=rows(source,"e1_matched.csv")
    candidates={(key(r),r["candidate"]):r for r in rows(source,"e1_candidates.csv") if r["arm"]=="joint"}
    rr=[]
    for r in pairs:
        p=candidates[key(r),r["candidate"]]
        a,b=int(r["grouped_ticks"]),int(r["same_placement_ungrouped_ticks"])
        assert a==int(p["actual_ticks"]) and a>0 and b>0
        gain=100*(b-a)/b
        rr.append(dict(**r,groups=p["groups"],placement=p["placement"],
            grouped_mean_ms=a/(1000*int(r["batch"])),ungrouped_mean_ms=b/(1000*int(r["batch"])),
            gain_pct=gain,sign="gain" if a<b else "loss" if a>b else "tie"))
    write(out/"matched_pairs.csv",rr)
    summary=[]
    for size,rs in sorted(group(rr,lambda r:int(r["functions"])).items()):
        c=Counter(r["sign"] for r in rs)
        summary.append(dict(functions=size,pairs=len(rs),gain=c["gain"],tie=c["tie"],loss=c["loss"],
            gain_gt_1pct=sum(r["gain_pct"]>1 for r in rs),loss_gt_1pct=sum(r["gain_pct"]<-1 for r in rs),
            median_gain_pct=median(r["gain_pct"] for r in rs)))
    write(out/"by_size.csv",summary)
    examples=[]
    for w in WORKFLOWS:
        subset=[r for r in rr if r["workflow"]==w]
        if subset:
            for sign in ("gain","tie","loss"):
                match=[r for r in subset if r["sign"]==sign]
                if match:
                    selected=max(match,key=lambda r:abs(r["gain_pct"]))
                    examples.append(dict(case=sign,**selected))
    if examples:write(out/"examples.csv",examples)
    fig,ax=plt.subplots(figsize=(8,4))
    labels=[str(r["functions"]) for r in summary];bottom=[0.]*len(summary)
    for field,label in (("gain","Melhora"),("tie","Empate"),("loss","Piora")):
        values=[100*r[field]/r["pairs"] for r in summary]
        ax.bar(labels,values,bottom=bottom,label=label);bottom=[a+b for a,b in zip(bottom,values)]
    ax.set(xlabel="Funções",ylabel="Pares (%)",ylim=(0,100));ax.legend()
    save(fig,out,"grouping_effect.png")
    print(f"{len(rr)} pares; veja by_size.csv e examples.csv")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    a=sub.add_parser("analyze");a.add_argument("--results",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=sub.add_parser("reproduce");a.add_argument("--archive",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.mode=="analyze":analyze(a.results,a.out)
    else:reproduce_e1(WORKFLOWS,a.archive,a.out)
if __name__=="__main__":main()

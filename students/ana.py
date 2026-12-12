"""E2/E3: assess learning without changing or tuning the frozen models."""
from students.common import *
METHODS=("always_placement","always_joint","heuristic","decision_tree","random_forest")
def analyze(source,out,e2=None):
    out=outdir(out);provenance(out,**({"e3":source,"e2":e2} if e2 else {"e3":source}))
    dev=rows(source,"development_labels.csv");test=rows(source,"test_timing.csv")
    sets={s:{r["workflow"] for r in dev if r["split"]==s} for s in ("train","validation")}
    sets["test"]={r["workflow"] for r in test}
    assert all(sets.values()) and sum(map(len,sets.values()))==len(set.union(*sets.values()))
    labels=[]
    for s in ("train","validation"):
        rs=[r for r in dev if r["split"]==s]
        labels.append(dict(split=s,graphs=len(sets[s]),contexts=len(rs),
            placement=sum(r["preferred_arm"]=="placement_only" for r in rs),
            joint=sum(r["preferred_arm"]=="joint" for r in rs)))
    write(out/"label_balance.csv",labels)
    truth={key(r):r for r in rows(source,"test_contexts.csv")}
    per=[]
    for (ctx,m),rs in group(test,lambda r:(key(r),r["method"])).items():
        assert len({r["trial"] for r in rs})==len(rs)
        assert len({r["arm"] for r in rs})==1
        arm=rs[0]["arm"];o=truth[ctx]
        optimum=int(o["joint_optimum_ticks"] if arm=="joint" else o["placement_optimum_ticks"])
        union=int(o["union_optimum_ticks"])
        assert union==min(int(o["joint_optimum_ticks"]),int(o["placement_optimum_ticks"]))
        assert all(int(r["actual_ticks"])==int(r["lower_ticks"])==optimum for r in rs)
        per.append(dict(**dict(zip(KEY,ctx)),method=m,arm=arm,
            union_regret_pct=100*(optimum-union)/union,
            total_ms=median(float(r["total_ms"]) for r in rs),
            selection_ms=median(float(r["selection_ms"]) for r in rs),
            evaluations=median(int(r["evaluated"]) for r in rs)))
    write(out/"per_context.csv",per)
    summary=[]
    for m in METHODS:
        rs=[r for r in per if r["method"]==m];assert len(rs)==len(truth)
        summary.append(dict(method=m,contexts=len(rs),joint_count=sum(r["arm"]=="joint" for r in rs),
            mean_union_regret_pct=mean(r["union_regret_pct"] for r in rs),
            median_total_ms=median(r["total_ms"] for r in rs),
            median_selection_ms=median(r["selection_ms"] for r in rs),
            simulations=sum(r["evaluations"] for r in rs)))
    write(out/"methods.csv",summary)
    choice=[]
    for (w,m),rs in sorted(group(per,lambda r:(r["workflow"],r["method"])).items()):
        choice.append(dict(workflow=w,method=m,contexts=len(rs),joint_count=sum(r["arm"]=="joint" for r in rs),
            distinct_choices=len({r["arm"] for r in rs})))
    write(out/"choices_by_graph.csv",choice)
    fig,ax=plt.subplots(figsize=(8,4))
    ax.barh([r["method"] for r in summary],[r["mean_union_regret_pct"] for r in summary])
    ax.set(xlabel="Regret médio em relação à união (%)");save(fig,out,"quality.png")
    fig,ax=plt.subplots(figsize=(8,4))
    ax.barh([r["method"] for r in summary],[r["median_total_ms"] for r in summary])
    ax.set(xlabel="Tempo mediano total (ms)");save(fig,out,"management.png")
    if e2:
        data=rows(e2,"e2_outcomes.csv");selected=[r for r in data if r["epsilon_pct"]=="5" and r["budget_kind"]=="evaluations"]
        b=[]
        for (m,budget),rs in sorted(group(selected,lambda r:(r["method"],int(r["budget"]))).items()):
            known=[r for r in rs if r["decision"]=="True"]
            b.append(dict(method=m,budget=budget,context_trials=len(rs),availability_pct=100*len(known)/len(rs),
                certificate_pct=100*sum(r["certified"]=="True" for r in rs)/len(rs),
                mean_regret_pct=mean(float(r["regret_pct"]) for r in known) if known else ""))
        write(out/"e2_budget.csv",b)
    print(f"{len(truth)} contextos de teste, {len(sets['test'])} grafos; veja methods.csv e choices_by_graph.csv")
def main():
    p=parser(__doc__);p.add_argument("--e2",type=Path);a=p.parse_args()
    analyze(a.results,a.out,a.e2)
if __name__=="__main__":main()

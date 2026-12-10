"""E03: aprendizado supervisionado para selecionar uma de nove estratégias."""
import argparse
from pathlib import Path
from statistics import mean
from collections import Counter
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import GroupShuffleSplit
import sklearn
from training.lab import scenario, candidates, features, FEATURE_NAMES, save_csv, manifest, plot_means

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--depth", type=int, default=4)
    p.add_argument("--out", type=Path, default=Path("training_outputs/e03/base"))
    a = p.parse_args()
    if a.depth < 1:
        p.error("depth deve ser positivo")
    items = []
    for group in range(120):
        for variant in range(6):
            s = scenario(group,variant)
            c = candidates(s)
            feasible = {key:v["latency_ms"] for key,v in c.items() if v["feasible"]}
            # Neste modelo didático Cloud comporta todos os serviços.
            if len(feasible) != 9:
                raise RuntimeError("Configuração inviável inesperada")
            best = min(feasible,key=lambda key:(feasible[key],key))
            items.append((group,variant,features(s),feasible,best))
    X = [i[2] for i in items]
    y = [i[4] for i in items]
    groups = [i[0] for i in items]
    train,test = next(GroupShuffleSplit(n_splits=1,test_size=0.25,random_state=42)
                      .split(X,y,groups))
    assert not ({groups[i] for i in train} & {groups[i] for i in test})
    fixed = min(items[0][3],key=lambda key:(mean(
        items[i][3][key]/items[i][3][y[i]] for i in train),key))
    models = {"tree":DecisionTreeClassifier(max_depth=a.depth,random_state=42),
              "forest":RandomForestClassifier(n_estimators=100,max_depth=a.depth,
                                             random_state=42,n_jobs=1)}
    predictions = {}
    for name, model in models.items():
        model.fit([X[i] for i in train],[y[i] for i in train])
        predictions[name] = model.predict([X[i] for i in test])
    predictions["fixed"] = [fixed]*len(test)
    predictions["heuristic"] = ["traffic+latency"]*len(test)
    rows, summary = [], []
    for name, preds in predictions.items():
        regrets = []
        for i,pred in zip(test,preds):
            g,v,x,c,best = items[i]
            regret = 100*(c[pred]-c[best])/c[best]
            regrets.append(regret)
            rows.append(dict(group=g,variant=v,method=name,prediction=pred,
                             best=best,latency_ms=c[pred],best_ms=c[best],
                             regret_pct=regret))
        summary.append(dict(method=name,accuracy=accuracy_score([y[i] for i in test],preds),
                            regret_pct=mean(regrets),max_regret_pct=max(regrets)))
    manifest(a.out,a)
    save_csv(a.out/"predictions.csv",rows)
    save_csv(a.out/"summary.csv",summary)
    save_csv(a.out/"dataset.csv",[
        dict(group=g,variant=v,split="train" if g in {groups[i] for i in train} else "test",
             **dict(zip(FEATURE_NAMES,x)),best=best,**c) for g,v,x,c,best in items])
    (a.out/"tree_rules.txt").write_text(export_text(models["tree"],feature_names=list(FEATURE_NAMES)),encoding="utf-8")
    (a.out/"model_info.txt").write_text(f"scikit-learn: {sklearn.__version__}\n"
        f"train groups: {len({groups[i] for i in train})}\ntest groups: {len({groups[i] for i in test})}\n"
        f"train labels: {dict(Counter(y[i] for i in train))}\n",encoding="utf-8")
    plot_means(summary,"method","regret_pct",a.out/"regret.png")
    for r in summary:
        print(r)
    print(f"{len(items)} cenários em {a.out}")

if __name__ == "__main__":
    main()

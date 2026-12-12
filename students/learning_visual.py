"""Teaching plots and reconstruction of the archived E3 decision tree.

Uses only stored development labels for fitting. The original validation
selection is reused; no test labels enter training. The reconstructed tree
may differ across sklearn versions, and is not a saved historical model.
"""
from students.common import *
import numpy as np
from sklearn.tree import DecisionTreeClassifier,plot_tree
from certified.gate_e3 import FEATURES

def main():
    p=parser(__doc__);a=p.parse_args();out=outdir(a.out);provenance(out,e3=a.results)
    dev=rows(a.results,"development_labels.csv")
    train=[r for r in dev if r["split"]=="train"];val=[r for r in dev if r["split"]=="validation"]
    test=rows(a.results,"test_contexts.csv")
    assert not ({r["workflow"] for r in train}&{r["workflow"] for r in val})
    assert not ({r["workflow"] for r in dev}&{r["workflow"] for r in test})
    chosen=[r for r in rows(a.results,"validation.csv") if r["method"]=="decision_tree" and r["selected"]=="True"]
    assert len(chosen)==1
    depth=int(float(chosen[0]["parameter"]))
    def X(rs):return np.asarray([[float(r["feature_"+f]) for f in FEATURES] for r in rs])
    y=np.asarray([int(float(r["relative_benefit"])>float(r["relative_cost"])) for r in train])
    model=DecisionTreeClassifier(max_depth=depth,min_samples_leaf=3,random_state=2027).fit(X(train),y)
    fig,ax=plt.subplots(figsize=(16,8))
    plot_tree(model,feature_names=list(FEATURES),class_names=[("Alocação","Conjunta")[int(c)] for c in model.classes_],
              filled=True,rounded=True,fontsize=9,ax=ax)
    ax.set_title("Árvore reconstruída dos rótulos de treino do E3")
    save(fig,out,"decision_tree.png")
    rr=rows(a.results,"per_context.csv");historic={key(r):r["arm"] for r in rr if r["method"]=="decision_tree"}
    pred=model.predict(X(test));comparison=[]
    for r,yhat in zip(test,pred):
        chosen_arm=("placement_only","joint")[int(yhat)]
        comparison.append(dict(**{k:r[k] for k in KEY},reconstructed=chosen_arm,
            archived=historic[key(r)],same=chosen_arm==historic[key(r)]))
    write(out/"tree_reconstruction.csv",comparison)
    fig,ax=plt.subplots(figsize=(7,4))
    left=[sum(r["preferred_arm"]=="placement_only" for r in rs) for rs in (train,val)]
    right=[sum(r["preferred_arm"]=="joint" for r in rs) for rs in (train,val)]
    ax.bar(["Treino","Validação"],left,label="Alocação");ax.bar(["Treino","Validação"],right,bottom=left,label="Conjunta")
    ax.set_ylabel("Contextos");ax.legend();save(fig,out,"label_balance.png")
    print("Árvore reconstruída: escolhas coincidentes",sum(r["same"] for r in comparison),"/",len(comparison))
    print("Use os resultados arquivados para a discussão científica.")
if __name__=="__main__":main()

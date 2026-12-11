"""Exact certificate checks with intentionally unhelpful learned rankings."""
import numpy as np
from certified import exact as ref,optimized as opt
from certified.scenarios import make
from certified.learning import METHODS,run,at_count,at_time

class BadRanking:
    def predict(self,x):
        # Deliberately prioritize high apparent demand (negative scores).
        return -np.log1p(x[:,8])

def main():
    from certified.gate_c import data_for
    from certified.learning import FEATURES
    d=data_for((20,"linear",6,"nominal",20,6),8,"validation")
    assert d[-1] and len(d[-1])==len(d[3])
    for row,x in zip(d[-1],d[4]):
        assert row["functions"]==6 and row["batch"]==6 and row["interval_ms"]==20
        assert all(row["feature_"+k]==v for k,v in zip(FEATURES,x))
    models={"direct":BadRanking(),"residual":BadRanking()}
    checked=0
    for top in ("linear","branch","fork_join"):
        for profile in ("nominal","stress"):
            s=make(20,top,12,profile,20)
            plans=ref.pool(s,24,123)[0]
            values=[ref.simulate(s,p,6) for p in plans];best=min(values)
            for method in METHODS:
                pp,tt,_=run(s,6,24,123,method,models)
                assert pp==plans and tt[-1]["upper"]==tt[-1]["lower"]==best
                prev=None
                for t in tt:
                    assert 0<t["lower"]<=best<=t["upper"]==values[t["chosen"]]
                    assert (t["upper"]-best)*t["lower"]<=(t["upper"]-t["lower"])*best
                    if prev is not None:
                        assert prev["lower"]<=t["lower"] and prev["upper"]>=t["upper"]
                        assert prev["evaluated"]<=t["evaluated"]
                        assert prev["elapsed_ns"]<=t["elapsed_ns"]
                    prev=t
                for eps in (0,5):
                    for k in (1,3,5,len(plans)):
                        t=at_count(tt,k,eps);assert t["evaluated"]<=k
                    assert at_time(tt,0,eps) is None
                    assert at_time(tt,tt[-1]["elapsed_ns"],eps) is not None
                if method in ("progressive","best_bound"):
                    fn=opt.progressive if method=="progressive" else opt.eager
                    q,_=fn(s,plans,6)
                    t=tt[-1];assert (t["chosen"],t["upper"],t["lower"],t["evaluated"])==q
                checked+=1
    print(f"Gate C passed: {checked} exact searches, including deliberately poor learned scores")
if __name__=="__main__":main()

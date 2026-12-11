"""Differential validation of the optimizations against unchanged Gate B."""
from dataclasses import replace
from certified import exact as ref,optimized as opt
from certified.scenarios import make

def main():
    candidates=0;searches=0
    for rep in (0,2):
        for top in ("linear","branch","fork_join"):
            for size in (6,24,96):
                for profile in ("nominal","stress"):
                    s=make(rep,top,size,profile,20)
                    # Non-power-of-two slot counts stress the LCM calculation.
                    if rep==2:s=replace(s,cores=(3,5,7),network=.7,interval=0.)
                    a=ref.pool(s,32,971+rep);b=opt.pool(s,32,971+rep)
                    assert a==b,(rep,top,size,profile,"pool mismatch")
                    plans=a[0];n=6
                    values=[ref.simulate(s,p,n) for p in plans]
                    for p,v in zip(plans,values):
                        st=opt.BoundState(s,p,n)
                        exact=ref.bounds(s,p,n)
                        assert tuple(st.value(k) for k in range(1,5))==exact
                        assert 0<exact[0]<=exact[1]<=exact[2]<=exact[3]<=v
                        candidates+=1
                    for eps in (0,5):
                        for budget in (1,3,len(plans)):
                            q=ref.search(s,plans,n,3,eps,budget,values)
                            for method in (opt.eager,opt.progressive):
                                r,counts=method(s,plans,n,eps,budget)
                                assert r[:2]==q[:2] and r[3]==q[3],(method.__name__,r,q)
                                # Lazy refinement can report a weaker gap at budget exhaustion.
                                assert r[2]<=q[2],(method.__name__,r,q)
                                assert r[2]<=min(values)<=r[1] and r[3]<=budget
                                if budget==len(plans):assert 100*(r[1]-r[2])<=eps*r[2]
                                searches+=1
    print(f"Gate B.1 differential checks passed: {candidates} candidates, {searches} searches")
if __name__=="__main__":main()

from fractions import Fraction
from dataclasses import replace
from study.model import Scenario,prepare,evaluate
from certified.exact import *
from certified.scenarios import make

def main():
    s=Scenario(0,"linear",(10.,),(24,),(),1.,20.)
    g=((0,),);d=contract(s,g);p=build(s,g,d,(0,))
    assert simulate(s,p,1)==102000
    assert simulate(s,p,2)==286000
    assert bounds(s,p,2)==(204000,286000,286000,286000)
    # Two-core fork-join: 12 ms at root, branches concurrently, 12 ms at sink.
    dag=replace(s,work=(1.,)*4,memory=(24,)*4,edges=((0,1,.1),(0,2,.1),(1,3,.1),(2,3,.1)),cores=(2,2,4))
    g=tuple((u,) for u in range(4));p=build(dag,g,contract(dag,g),(0,)*4)
    assert simulate(dag,p,1)==36000
    assert bounds(dag,p,1)[-1]==36000
    # Cloud single function: analytical source+CPU+sink path.
    g=((0,),);p=build(s,g,contract(s,g),(2,))
    expected=route_time(p.source[0])+p.cpu[0]+route_time(p.sink[0])
    assert simulate(s,p,1)==expected==bounds(s,p,1)[-1]
    for top in ("linear","branch","fork_join"):
        for n in (6,24):
            s=make(0,top,n,"stress",20)
            ps,_,_=pool(s,16,123)
            assert ps==pool(s,16,123)[0]
            values=[simulate(s,p,6) for p in ps]
            for p,v in zip(ps,values):
                b=bounds(s,p,6);assert 0<b[0]<=b[1]<=b[2]<=b[3]<=v
            for level in range(4):
                for eps in (0,5):
                    for budget in (1,3,len(ps)):
                        _,u,b,k=search(s,ps,6,level,eps,budget,values)
                        assert b<=min(values)<=u and k<=budget
                        if budget==len(ps):assert 100*(u-b)<=eps*b
    print("Exact Gate B: analytical cases, integer simulation, rational bounds, deterministic pools and certificates passed")
if __name__=="__main__":main()

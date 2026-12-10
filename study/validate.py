"""Analytical checks of the pilot DES (not calibration against real hardware)."""
from dataclasses import replace
import math
from study.model import *

def close(a,b): assert math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-9),(a,b)
def main():
    s=Scenario(0,"linear",(10.,),(24,),(),1.,20.)
    r=evaluate(s,"none","edge",requests=1)
    close(r["mean_ms"],102.)
    # Two requests on one CPU: 102 ms then 184 ms at arrival t=20.
    close(evaluate(s,"none","edge",requests=2)["mean_ms"],143.)
    # Cloud: two hops each way with different payloads.
    r=evaluate(s,"none","cloud",requests=1)
    close(r["mean_ms"],transfer(s,0,2,.05)+8.25+transfer(s,2,0,.01))
    close(r["traffic_mb_hop"],.12)
    chain=replace(s,work=(10.,10.),memory=(24,24),edges=((0,1,.1),))
    close(evaluate(chain,"none","edge",requests=1)["mean_ms"],204.)
    close(evaluate(chain,"pairs","edge",requests=1)["mean_ms"],202.)
    dag=replace(s,work=(1.,1.,1.,1.),memory=(24,)*4,
                edges=((0,1,.1),(0,2,.1),(1,3,.1),(2,3,.1)),
                cores=(2,2,4))
    close(evaluate(dag,"none","edge",requests=1)["mean_ms"],36.)
    assert len(grouping(dag,"traffic",0)[0])==4
    assert not evaluate(replace(s,mem=(1,1,1)),"none","edge")["feasible"]
    for g in range(27):
        s=make_scenario(g,1.,20.)
        assert s==make_scenario(g,1.,20.)
        for f in FUSIONS:
            groups,edges,*_=grouping(s,f)
            assert sorted(v for group in groups for v in group)==list(range(s.n))
            topology_order(len(groups),edges)
            for p in POLICIES:
                r=evaluate(s,f,p)
                assert r["feasible"] and r["p95_ms"]>0 and r["mean_ms"]>0
                assert r==evaluate(s,f,p)
        assert deterministic_choice(s) in CANDIDATES
    # Analytical link FIFO: two simultaneous transfers, propagation outside resource.
    e=Engine(); resource=Resource(e,1); completed=[]
    for _ in range(2): resource.request(10,lambda: e.at(e.now+5,lambda:completed.append(e.now)))
    e.run(); assert completed==[15.,25.]
    print("DES pilot: analytical, dependency, feasibility and determinism checks passed")
if __name__=="__main__": main()

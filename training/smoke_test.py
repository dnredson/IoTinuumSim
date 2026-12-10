"""Verificações mínimas do modelo didático; não validam o simulador científico."""
from training.lab import scenario, fuse, evaluate, candidates, transfer, FUSIONS

def main():
    assert transfer(0,0,1,1) == (0,0)
    assert transfer(0,1,1,1) == (805,1)
    for g in range(20):
        s = scenario(g,0)
        assert s == scenario(g,0)
        for mode in FUSIONS:
            groups = fuse(s,mode)
            assert [i for group in groups for i in group] == list(range(s["n"]))
            assert all(1 <= len(group) <= 3 for group in groups)
        c = candidates(s)
        assert len(c) == 9
        assert all(v["feasible"] and v["latency_ms"] > 0 for v in c.values())
        assert evaluate(s,"none","fog_fixed")["services"] == s["n"]
    print("Verificações didáticas OK")

if __name__ == "__main__":
    main()

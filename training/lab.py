"""Modelo didático analítico de uma cadeia de funções. NÃO é o simulador científico."""
import csv
import json
import platform
import random
from pathlib import Path

FUSIONS = ("none", "pairs", "traffic")
POLICIES = ("cloud", "edge", "latency")
STAGES = ("mist", "fog", "cloud")
SPEED = (100, 400, 1600)  # unidades de trabalho/s (valores fictícios)
MEMORY = (128, 512, 4096)  # MB, limite por serviço; não modela memória agregada
BW = (10, 50)  # Mbps, valores fictícios
PROP = (5, 40)  # ms, unidirecional

def scenario(group, variant):
    """Mesmo grupo => mesma cadeia base; variantes mudam somente o contexto."""
    graph = random.Random(10000 + group)
    rng = random.Random(30000 + group * 100 + variant)
    n = graph.choice((5, 8, 12))
    scale = rng.choice((0.5, 1.0, 4.0))
    data_scale = rng.choice((0.2, 1.0, 5.0))
    return dict(group=group, variant=variant, n=n,
                work=[round(graph.uniform(2, 15)*scale, 4) for _ in range(n)],
                memory=[graph.choice((24, 48, 80)) for _ in range(n)],
                payload=[round(graph.uniform(0.01, 0.5)*data_scale, 5) for _ in range(n-1)],
                network=rng.choice((0.3, 1.0, 3.0)), source_mb=0.05, result_mb=0.01)

def fuse(s, mode, threshold=0.25):
    """Partições contíguas de uma cadeia; limite de três funções por grupo."""
    if mode not in FUSIONS:
        raise ValueError(mode)
    groups = [[0]]
    for i in range(1, s["n"]):
        join = ((mode == "pairs" and len(groups[-1]) < 2)
                or (mode == "traffic" and len(groups[-1]) < 3
                    and s["payload"][i-1] >= threshold))
        if join:
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups

def transfer(a, b, mb, network):
    """Latência em ms e MB-enlace (cada salto contabiliza os bytes)."""
    links = range(min(a,b), max(a,b))
    return (sum(network*(PROP[k] + 8000*mb/BW[k]) for k in links),
            mb*abs(a-b))

def evaluate(s, fusion, policy, threshold=0.25):
    groups = fuse(s, fusion, threshold)
    latency = traffic = 0.0
    previous = 0
    stages = []
    for index, g in enumerate(groups):
        work = sum(s["work"][i] for i in g)
        mem = sum(s["memory"][i] for i in g)
        mb = s["source_mb"] if index == 0 else s["payload"][g[0]-1]
        feasible = [k for k in range(3) if mem <= MEMORY[k]]
        if not feasible:
            return dict(feasible=False, services=len(groups), latency_ms=None,
                        traffic_mb_hop=None, placement="")
        def cost(k):
            t, _ = transfer(previous,k,mb,s["network"])
            # 2 ms de overhead por serviço; retorno incluído na última decisão.
            return t + 2 + 1000*work/SPEED[k] + (
                transfer(k,0,s["result_mb"],s["network"])[0] if index==len(groups)-1 else 0)
        if policy == "cloud":
            k = max(feasible)
        elif policy == "edge":
            k = min(feasible)
        elif policy == "latency":
            k = min(feasible, key=lambda k:(cost(k),k))
        elif policy == "fog_fixed":
            if 1 not in feasible:
                return dict(feasible=False, services=len(groups), latency_ms=None,
                            traffic_mb_hop=None, placement="")
            k = 1
        else:
            raise ValueError(policy)
        t, bytes_hop = transfer(previous,k,mb,s["network"])
        latency += t + 2 + 1000*work/SPEED[k]
        traffic += bytes_hop
        stages.append(STAGES[k])
        previous = k
    t, bytes_hop = transfer(previous,0,s["result_mb"],s["network"])
    return dict(feasible=True, services=len(groups), latency_ms=round(latency+t,6),
                traffic_mb_hop=round(traffic+bytes_hop,6), placement="/".join(stages))

def features(s):
    return [s["n"], sum(s["work"]), max(s["work"]), sum(s["payload"]),
            max(s["payload"]), sum(s["memory"]), s["network"]]

FEATURE_NAMES = ("n_functions", "total_work", "max_work", "total_payload",
                 "max_payload", "total_memory", "network_factor")

def candidates(s):
    return {f"{f}+{p}": evaluate(s,f,p) for f in FUSIONS for p in POLICIES}

def save_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("Sem registros")
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def manifest(out, args):
    out.mkdir(parents=True, exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(
        {"purpose":"training_only", "python":platform.python_version(),
         "model":"analytical_chain_v1", "arguments":vars(args)},
        indent=2, default=str), encoding="utf-8")

def plot_means(rows, group, metric, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from statistics import mean
    labels = list(dict.fromkeys(r[group] for r in rows))
    values = [mean(r[metric] for r in rows if r[group]==k and r[metric] is not None)
              for k in labels]
    fig, ax = plt.subplots(figsize=(8,4))
    ax.bar(labels,values)
    ax.set_ylabel(metric)
    ax.set_title("Exercício didático — média descritiva")
    ax.tick_params(axis="x",labelrotation=15)
    fig.tight_layout()
    fig.savefig(path,dpi=150)
    plt.close(fig)

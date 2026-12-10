"""E02: políticas de alocação, mantendo agrupamento em pares."""
import argparse
from pathlib import Path
from training.lab import POLICIES, scenario, evaluate, save_csv, manifest, plot_means

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--network", type=float, default=1.0)
    p.add_argument("--out", type=Path, default=Path("training_outputs/e02/base"))
    a = p.parse_args()
    if a.network <= 0:
        p.error("network deve ser positivo")
    rows = []
    for group in range(20):
        for variant in range(3):
            s = scenario(group,variant)
            s["network"] *= a.network
            for policy in POLICIES:
                result = evaluate(s,"pairs",policy)
                rows.append(dict(group=group,variant=variant,policy=policy,
                                 network_factor=s["network"],network_multiplier=a.network,
                                 n=s["n"],**result))
    manifest(a.out,a)
    save_csv(a.out/"results.csv",rows)
    plot_means(rows,"policy","latency_ms",a.out/"latency.png")
    plot_means(rows,"policy","traffic_mb_hop",a.out/"traffic.png")
    print(f"{len(rows)} linhas em {a.out}")

if __name__ == "__main__":
    main()

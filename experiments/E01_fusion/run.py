"""E01: agrupamento de funções, mantendo alocação fixa no Fog."""
import argparse
from pathlib import Path
from training.lab import FUSIONS, scenario, fuse, evaluate, save_csv, manifest, plot_means

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--threshold", type=float, default=0.25)
    p.add_argument("--out", type=Path, default=Path("training_outputs/e01/base"))
    a = p.parse_args()
    if a.threshold < 0:
        p.error("threshold deve ser não negativo")
    rows = []
    for group in range(20):
        for variant in range(3):
            s = scenario(group,variant)
            for mode in FUSIONS:
                result = evaluate(s,mode,"fog_fixed",a.threshold)
                rows.append(dict(group=group,variant=variant,fusion=mode,
                                 threshold_mb=a.threshold,n=s["n"],
                                 groups=str(fuse(s,mode,a.threshold)),**result))
    manifest(a.out,a)
    save_csv(a.out/"results.csv",rows)
    plot_means(rows,"fusion","latency_ms",a.out/"latency.png")
    plot_means(rows,"fusion","services",a.out/"services.png")
    print(f"{len(rows)} linhas em {a.out}")

if __name__ == "__main__":
    main()

# IoTinuumSim

Research prototype for simulation-based evaluation of function grouping and service placement in the IoT Computing Continuum. Intended venue: WGRS 2027 (SBRC workshop), subject to the official call. The focus is exploratory service management and the conditions under which lightweight learning adds value, rather than a claim of a new general-purpose optimizer.

## Status

Exploratory v2 discrete-event pilot, independent student tutorials and manuscript scaffold. The v1 training was functionally checked locally; no confirmatory scientific results or established novelty claims yet. The January main-track deadline is no longer the target for this project.

## Manuscript

The SBC LaTeX manuscript uses `main.tex` as the root document. Import the repository into Overleaf and select pdfLaTeX. The template and bibliography style are retained from the existing SBRC project.

## Reproducibility

See `PROJECT_STATE.md` for the project status and next steps. See the [exploratory v2 protocol](study/PROTOCOL.md) for assumptions and the remaining gates before a confirmatory campaign.

## Laboratório guiado (português)

Piloto experimental v2: comece pela [instalação e teoria comum](study/README.md), depois escolha a sua atividade:

- [E01 — Agrupamento de funções](experiments/E01_fusion/README.md)
- [E02 — Alocação de serviços](experiments/E02_placement/README.md)
- [E03 — Aprendizado supervisionado](experiments/E03_learning/README.md)

Os novos exercícios usam um motor de simulação de eventos discretos em Python, com DAGs, filas e seleção de estratégias. O [laboratório analítico v1](training/README.md) permanece disponível como material opcional; não misture seus resultados com os do piloto. O piloto v2 requer execução local e revisão metodológica antes do uso científico confirmatório.

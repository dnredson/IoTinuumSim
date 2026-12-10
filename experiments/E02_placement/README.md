# E02 — Alocação de serviços no gerenciamento do continuum

Objetivo: investigar os trade-offs de computação, rede, carga e granularidade na alocação. Dedicação sugerida: 3–5 horas. O destino pretendido é o WGRS 2027.

## 1. Prepare o ambiente

Siga o [tutorial comum v2](../../study/README.md) e rode `python -m study.validate`. Leia o [protocolo](../../study/PROTOCOL.md). Você não depende dos resultados de E01.

## 2. Aprenda os conceitos

Cloud-first escolhe o estágio mais remoto viável. Edge-first escolhe o mais próximo viável. Latency-aware usa uma estimativa local de conclusão a partir dos predecessores, comunicação e computação, incluindo retorno ao Mist quando avalia um terminal. Não é um ótimo global e ignora contenção na decisão; a execução simulada inclui filas. Leia `prepare` e `evaluate` em `study/model.py`.

Faça um cálculo manual: uma função de 10 unidades de trabalho e 24 MB, entrada de 0,05 MB no Mist. Compare o custo parcial de computar no Mist e Fog, sem retorno, com fator de rede 1 e 3. Use os parâmetros nominais e o overhead do protocolo. O que muda quando há requisições simultâneas competindo por um núcleo?

## 3. Escreva uma hipótese

Qual política tende a ser melhor quando a rede piora? E quando o intervalo de chegada é menor? O agrupamento muda a resposta? Uma política adaptativa pode perder por ignorar as filas? Registre antes de executar.

## 4. Execute as duas campanhas

```bash
python -m experiments.E02_placement.study --profile nominal --out study_outputs/e02/base
python -m experiments.E02_placement.study --profile stress --out study_outputs/e02/modified
```

São 81 grupos × 3 condições de rede × 2 intervalos × 3 agrupamentos × 3 políticas = 4.374 avaliações em cada campanha. O perfil stress altera simultaneamente capacidade de CPU, núcleos, banda e overhead; é um teste de robustez, não permite atribuir a diferença a um único parâmetro. Para isolar rede e carga, compare níveis dentro de cada perfil mantendo grupo, fusão e política fixos.

## 5. Leia os resultados

results.csv registra group, topology, network, interval_ms, fusion, policy, placement, mean_ms, p95_ms, traffic_mb_hop, feasible. Os estágios são 0 Mist, 1 Fog, 2 Cloud. summary.csv separa condições; paired_ci.csv mostra diferenças relativas de latência frente a cloud, com agrupamento e contexto iguais e bootstrap por grafo. Delta negativo favorece a política analisada. Os gráficos mostram médias descritivas. Não conclua sobre consumo energético ou perda de pacotes.

## 6. Interprete e entregue

1. Mostre o cálculo manual e a hipótese.
2. Escolha um grupo e compare as três políticas com a mesma fusão, variando apenas a rede. A alocação mudou? A latência também?
3. Fixe o fator de rede e compare os intervalos de chegada; explique o papel das filas.
4. Compare o mesmo cenário em nominal e stress; explique por que a mudança de várias capacidades não permite identificar uma causa isolada.
5. Use paired_ci.csv para discutir uma política em uma topologia e descreva uma limitação.

Entregue as duas pastas, comandos, gráficos e respostas (5–10 linhas por questão). O [exercício v1](../../training/README.md) é opcional. Não é necessário escrever o artigo.

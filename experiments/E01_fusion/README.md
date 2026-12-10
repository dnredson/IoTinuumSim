# E01 — Agrupamento de funções no gerenciamento de serviços

Objetivo: investigar como a granularidade e a estrutura da aplicação interagem com a alocação. Dedicação sugerida: 3–5 horas, ajustável após o teste local. O destino pretendido é o WGRS 2027. Não precisamos provar que o agrupamento é sempre melhor.

## 1. Prepare o ambiente

Siga o [tutorial comum v2](../../study/README.md), incluindo `python -m study.validate`. Leia a descrição do modelo e o [protocolo](../../study/PROTOCOL.md).

## 2. Aprenda os conceitos

Uma função é uma etapa lógica; um serviço pode reunir várias funções. Agrupar reduz overhead e fronteiras de comunicação, mas aumenta a demanda de memória e pode limitar onde o serviço é executado. Em um DAG com ramificações, não é correto fundir arbitrariamente quaisquer vértices: a dependência precisa ser preservada.

Leia a função `grouping` em `study/model.py`. As estratégias são none (sem fusão), pairs (até duas funções adjacentes de uma cadeia não ramificada) e traffic (até três, se o volume da aresta atingir o limiar). Só contraímos arestas em que o predecessor tem uma única saída e o sucessor uma única entrada. Isso evita eliminar paralelismo entre ramos.

Desenhe uma cadeia F1→F2→F3→F4→F5 com arestas de 0,10; 0,50; 0,40; 0,05 MB. Indique os grupos com limiares 0,25 e 0,50 MB. Depois desenhe um fork-join com F1→F2, F1→F3, F2→F4, F3→F4. Explique por que essas arestas não são candidatas à fusão nesse algoritmo.

## 3. Escreva uma hipótese

Você espera que agrupar reduza latência sob alocação fixa no Fog? E quando a alocação é sensível à latência? O efeito será semelhante em cadeias e fork-join? Anote antes de executar.

## 4. Execute a campanha base e a modificação

```bash
python -m experiments.E01_fusion.study --threshold 0.25 --out study_outputs/e01/base
python -m experiments.E01_fusion.study --threshold 0.50 --out study_outputs/e01/modified
```

São 81 grupos de aplicações × 3 condições de rede × 2 intervalos de chegada × 3 agrupamentos × 2 políticas = 2.916 avaliações em cada campanha. O grupo identifica o mesmo DAG e a mesma realização de demandas e dados. As políticas são fog_fixed (controle de alocação) e latency (escolha gulosa sensível a latência). Os dois comandos mantêm os mesmos grupos e contextos; só o limiar muda.

## 5. Leia os resultados

results.csv: group, topology, n, network, interval_ms, fusion, policy, services, mean_ms, p95_ms, traffic_mb_hop, placement (0 Mist, 1 Fog, 2 Cloud). Cada linha é uma avaliação de um cenário e candidato, não seis observações independentes. summary.csv agrupa por fatores. paired_ci.csv compara cada fusão com none, mantendo política e cenário iguais; delta negativo significa menor latência. O intervalo de confiança é um bootstrap exploratório de grupos, não prova definitiva. latency.png e traffic.png mostram médias descritivas; use o CSV para separar topologia e contexto.

## 6. Interprete e entregue

1. Entregue os dois desenhos e sua hipótese. Explique o que acontece com paralelismo.
2. Encontre um grupo e contexto em que traffic muda quando o limiar passa de 0,25 para 0,50; compare número de serviços, latência e tráfego. Se não houver em certa topologia, explique por quê.
3. Compare none, pairs e traffic para o mesmo cenário, com fog_fixed e latency. A alocação muda o efeito do agrupamento?
4. Consulte paired_ci.csv. Qual o contraste mais interessante por topologia? Por que não podemos tratar as seis requisições como seis grafos independentes?
5. Identifique uma limitação do modelo e uma extensão para validação científica.

Entregue as duas pastas, comandos, gráficos e suas respostas (5–10 linhas por questão). O [exercício v1](../../training/README.md) continua opcional. Não é necessário escrever o artigo.

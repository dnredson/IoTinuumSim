# E02 — Alocação de serviços (Service Placement)

**Objetivo:** compreender o trade-off entre velocidade computacional e comunicação no IoTinuum.

Tempo previsto: 2–4 horas. Este é um exercício de treinamento; não use seus resultados no artigo.

**Relação com o WGRS:** a alocação é uma decisão de gerenciamento de recursos distribuídos. Seu papel é identificar condições em que políticas simples ganham ou perdem e explicar o custo computacional e de comunicação. Não há uma política que precisamos provar vencedora.

## Passo 1 — Preparação

Siga o [tutorial de instalação e modelo comum](../../training/README.md). Você não precisa do código ou dos resultados de E01.

## Passo 2 — Entenda a teoria

Alocação (placement ou binding) associa cada serviço a um nó que satisfaça suas restrições. Um nó próximo dos sensores reduz deslocamento de dados, mas pode ter menor capacidade computacional. Um nó na nuvem pode executar mais rapidamente, porém requer comunicação adicional.

Neste exercício o agrupamento é sempre em pares. Comparamos:
- `cloud`: escolhe o estágio mais distante (Cloud) que comporta o serviço.
- `edge`: escolhe o estágio mais próximo do Mist que comporta o serviço.
- `latency`: escolhe o estágio viável com menor custo local estimado de comunicação e computação; na última etapa considera o retorno ao Mist. É uma heurística gulosa, não um ótimo global.

Leia a função `evaluate` em `training/lab.py`. Identifique como a memória exclui nós inviáveis e como a função `transfer` calcula o custo de um enlace.

## Passo 3 — Faça uma previsão

Considere um serviço com 10 unidades de trabalho que exige 50 MB de memória e recebe 0,05 MB de dados no Mist. Desconsidere os 2 ms de overhead, que são iguais nas duas opções, e o retorno para este cálculo parcial. Calcule o tempo local (Mist) e o tempo de enviá-lo ao Fog (computação + comunicação). Repita com a latência de rede multiplicada por 3. Qual destino parece melhor em cada caso? Anote sua hipótese sobre as três políticas.

## Passo 4 — Execute a referência

```bash
python -m experiments.E02_placement.run --network 1 --out training_outputs/e02/base
```

O programa usa 60 cenários e três políticas, gerando 180 linhas. Observe `policy`, `network_factor`, `placement`, `latency_ms` e `traffic_mb_hop`. Abra `latency.png` e `traffic.png`. O multiplicador 1 preserva a condição de rede de cada cenário.

## Passo 5 — Piora controlada da rede

```bash
python -m experiments.E02_placement.run --network 3 --out training_outputs/e02/modified
```

O multiplicador 3 aumenta os custos simulados de propagação e transmissão; não muda a cadeia, as capacidades dos nós nem o agrupamento. Compare o mesmo `group` e `variant` entre as duas execuções, e procure uma mudança de decisão na política `latency`. Não trate o multiplicador como medida real de uma rede.

## Passo 6 — Interprete e entregue

1. Mostre o cálculo manual e explique o trade-off entre Mist e Fog.
2. A política Cloud-first teve sempre menor latência? Mostre pelo menos um cenário que sustente sua resposta.
3. Escolha um cenário e compare o placement antes/depois para a política Latency-aware. Se não mudou, explique por quê ou procure outro cenário.
4. Explique por que a decisão local não garante a melhor alocação global; cite uma limitação do modelo.

Entregue as duas pastas, os gráficos, o cálculo manual, comandos e respostas. Não é necessário escrever uma seção do artigo.

## Próxima etapa

Após a discussão do exercício, a coordenação fornecerá a versão científica validada e as configurações definitivas. O destino pretendido é o WGRS 2027, sujeito à chamada oficial. Não use o prazo de janeiro da trilha principal como prazo deste workshop. Preserve as hipóteses, os resultados e as respostas individuais para a reunião; a redação e integração do artigo ficarão com a coordenação.

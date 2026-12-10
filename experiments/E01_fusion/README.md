# E01 — Agrupamento de funções (Function Fusion)

**Objetivo:** compreender como agrupar funções altera o número de serviços, o overhead e as possibilidades de alocação. Não é necessário implementar um compilador.

Tempo previsto: 2–4 horas. Este é um exercício de treinamento; não use seus resultados no artigo.

**Relação com o WGRS:** o agrupamento define as unidades de gerenciamento de serviços. Seu papel é explicar quando reduzir fronteiras pode diminuir overhead e quando pode limitar a alocação. Não é necessário demonstrar uma melhoria universal; resultados negativos também são informativos.

## Passo 1 — Preparação

Siga o [tutorial de instalação e modelo comum](../../training/README.md). Faça os comandos na raiz do projeto.

## Passo 2 — Entenda a teoria

Uma função representa uma etapa lógica. Um serviço pode conter uma ou várias funções. Agrupar duas funções consecutivas reduz fronteiras de serviço; porém aumenta os requisitos de memória e reduz a liberdade de alocação. As dependências originais precisam ser preservadas.

Exemplo: F1 → F2 → F3 → F4. Sem agrupamento temos quatro serviços. Em pares temos [F1,F2] e [F3,F4]. Na estratégia orientada à comunicação, juntamos funções consecutivas se os dados entre elas atingirem um limiar, respeitando no máximo três funções por grupo.

Leia `training/lab.py`, especificamente a função `fuse`. Identifique a condição que decide quando juntar uma função ao grupo anterior. Neste exercício os serviços ficam fixos no Fog: a redução de fronteiras muda o overhead por serviço, mas não o tráfego entre estágios internos. Assim evitamos confundir agrupamento com alocação. O estudo científico posterior avaliará ambos.

## Passo 3 — Faça uma previsão

Desenhe no papel uma cadeia com cinco funções e volumes entre elas de 0,10; 0,50; 0,40; 0,05 MB. Escreva como ficaria o agrupamento usando limiar 0,25 MB e limite de três funções. O que acontece quando aumentamos o limiar para 0,50 MB? Qual estratégia você espera que tenha menor latência no Fog? Por quê?

## Passo 4 — Execute a referência

```bash
python -m experiments.E01_fusion.run --threshold 0.25 --out training_outputs/e01/base
```

O programa gera 20 cadeias base, três variantes por cadeia e três estratégias: 180 linhas em `results.csv`. Abra o CSV e observe `group`, `variant`, `fusion`, `groups`, `services`, `latency_ms` e `traffic_mb_hop`. Cada linha representa uma combinação de cenário e estratégia. Abra também `latency.png` e `services.png`.

## Passo 5 — Modifique um fator

```bash
python -m experiments.E01_fusion.run --threshold 0.50 --out training_outputs/e01/modified
```

Não altere outros parâmetros. Compare as mesmas cadeias e variantes entre as duas execuções. O limiar é dado em MB, não em ms. As estratégias `none` e `pairs` devem permanecer iguais.

## Passo 6 — Interprete e entregue

1. Explique a diferença entre função e serviço, usando seu desenho.
2. Encontre um cenário em que o limiar alterou o agrupamento. Compare número de serviços e latência antes/depois.
3. Por que o tráfego entre estágios não muda neste experimento? Como um agrupamento poderia afetá-lo se a alocação fosse livre?
4. Quais limitações impedem generalizar a conclusão para um ambiente real?

Entregue as duas pastas, os desenhos ou uma imagem deles, os gráficos, os comandos e as respostas. Não é necessário escrever uma seção do artigo.

## Próxima etapa

Após a discussão do exercício, a coordenação fornecerá a versão científica validada e as configurações definitivas. O destino pretendido é o WGRS 2027, sujeito à chamada oficial. Não use o prazo de janeiro da trilha principal como prazo deste workshop. Preserve as hipóteses, os resultados e as respostas individuais para a reunião; a redação e integração do artigo ficarão com a coordenação.

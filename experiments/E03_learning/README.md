# E03 — Seleção de estratégias com inteligência artificial

**Objetivo:** utilizar aprendizado supervisionado para escolher uma combinação de agrupamento e alocação a partir de informações do cenário.

Tempo previsto: 3–5 horas. Este é um exercício de treinamento, não a avaliação científica final. Não exige GPU, RL, GNN ou código dos demais alunos.

**Relação com o WGRS:** investigaremos quando vale a pena utilizar IA para auxiliar o gerenciamento de serviços. Não é obrigatório que a IA supere as regras; explique também resultados equivalentes ou piores. A comparação final incluirá um seletor determinístico sensível ao contexto e o custo de decisão, além da qualidade; este exercício usa baselines simplificadas.

## Passo 1 — Preparação

Siga o [tutorial de instalação e modelo comum](../../training/README.md). O dataset será gerado automaticamente pelo código, sem depender de E01 ou E02.

## Passo 2 — Entenda a teoria

Cada cenário contém uma cadeia de funções, demanda computacional, dados trocados, memória e condição de rede. Existem nove alternativas: três agrupamentos × três políticas de alocação. O código avalia as nove e escolhe a de menor latência como rótulo. Em caso de empate, usa a ordem alfabética. Isso é o melhor candidato do conjunto, não o ótimo global de todos os placements possíveis.

Uma árvore de decisão aprende regras do tipo “se a carga for menor que X, seguir para determinado ramo”. Uma Random Forest combina muitas árvores; o treinamento utiliza exemplos já rotulados. O parâmetro `max_depth` limita a profundidade de cada árvore. Uma árvore pequena pode generalizar melhor, mas também pode ser simples demais para capturar padrões.

Leia `experiments/E03_learning/run.py`: encontre X (entradas), y (rótulos), a chamada `fit` e a chamada `predict`. O modelo recebe sete atributos anteriores à decisão. Ele não recebe as latências das nove alternativas como entradas, porque elas só estariam disponíveis após avaliá-las.

A separação de treino e teste é feita por grupos de cadeias: variantes da mesma cadeia não podem aparecer nos dois conjuntos. As sementes são fixas. O modelo de referência fixo é escolhido apenas usando o treino; uma heurística fixa traffic+latency também é comparada no teste.

## Passo 3 — Faça uma previsão

Antes de rodar, escreva o que espera que aconteça ao aumentar a profundidade máxima de 4 para 8. A acurácia de teste necessariamente melhora? Por que um modelo com menor acurácia pode ainda produzir uma latência próxima da melhor alternativa?

## Passo 4 — Execute o treinamento de referência

```bash
python -m experiments.E03_learning.run --depth 4 --out training_outputs/e03/base
```

O código gera 120 grupos × 6 variantes = 720 cenários e avalia as nove combinações. O teste usa 30 grupos (180 cenários); o treino usa os outros 90 (540). Confira `model_info.txt` e a coluna `split` de `dataset.csv`. Em `summary.csv` estão os resultados de quatro métodos: tree, forest, fixed e heuristic. Em `predictions.csv` estão as decisões no teste. Abra `tree_rules.txt` e `regret.png`.

Acurácia = fração de previsões exatamente iguais ao rótulo. Regret (%) = 100 × (latência da estratégia recomendada − latência do melhor candidato)/latência do melhor candidato. Exemplo: 110 ms versus 100 ms implica regret de 10%. Menor regret é melhor. Empates podem reduzir a acurácia sem prejudicar a latência.

## Passo 5 — Modifique a profundidade

```bash
python -m experiments.E03_learning.run --depth 8 --out training_outputs/e03/modified
```

Compare `summary.csv` e as regras das árvores. O conjunto de treino e teste deve permanecer o mesmo. Este exercício usa o teste para aprender a interpretar diferenças; no estudo científico, hiperparâmetros deverão ser escolhidos em validação separada, mantendo um teste final intocado.

## Passo 6 — Interprete e entregue

1. Explique a diferença entre entrada, rótulo, treino e teste; por que separar por grupo?
2. Compare acurácia e regret médio da árvore e floresta nas duas profundidades. A melhor acurácia sempre coincide com o menor regret?
3. Escolha uma regra em tree_rules.txt e interprete com suas palavras. Escolha uma previsão incorreta e calcule manualmente o regret.
4. Compare com a estratégia fixa e a heurística. O modelo realmente melhorou as decisões? Quais limitações impedem afirmar que funcionaria em um sistema real?

Entregue as duas pastas, gráficos, comandos, respostas e a versão do scikit-learn. Não é necessário escrever uma seção do artigo.

## Próxima etapa

Após a discussão do exercício, a coordenação fornecerá a versão científica validada e as configurações definitivas. O destino pretendido é o WGRS 2027, sujeito à chamada oficial. Não use o prazo de janeiro da trilha principal como prazo deste workshop. Preserve as hipóteses, os resultados e as respostas individuais para a reunião; a redação e integração do artigo ficarão com a coordenação.

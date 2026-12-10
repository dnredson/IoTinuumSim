# E03 — IA para gerenciamento de serviços: além da acurácia

Objetivo: entender se acertar a classe da melhor estratégia implica boas decisões operacionais e comparar classificação com regressão de custo. Dedicação sugerida: 4–6 horas. Não exige GPU nem resultados de E01/E02. O destino pretendido é o WGRS 2027.

## 1. Prepare o ambiente

Siga o [tutorial comum v2](../../study/README.md), rode `python -m study.validate` e leia o [protocolo](../../study/PROTOCOL.md).

## 2. Aprenda a teoria

Cada cenário combina um DAG, demandas, dados, rede e carga. Avaliamos nove combinações (3 agrupamentos × 3 políticas). O rótulo é a combinação de menor latência média simulada, entre esses candidatos, com desempate alfabético. O melhor dos nove não é um ótimo global.

Classificação: Decision Tree e Random Forest aprendem a prever o rótulo. Regressão: Random Forest aprende a estimar o log da latência de cada candidato e seleciona o menor valor previsto. O log reduz a influência das escalas de latência. Em ambos os casos, as entradas são informações do cenário disponíveis antes da decisão; os custos avaliados são alvos de treinamento e nunca entradas. Leia `fit`, `predict` e `regret` em `experiments/E03_learning/study.py`.

Acurácia mede a fração de escolhas iguais ao rótulo. Regret = 100 × (latência selecionada − melhor latência) / melhor latência. Exemplo: 110 ms versus 100 ms = 10%. Um erro pequeno e um erro de 500 ms pesam igual na acurácia; não no regret. Faça um exemplo manual com três cenários para mostrar a diferença.

Baselines: fixed é a estratégia única escolhida pelos dados de desenvolvimento; deterministic usa estimativa contextual de caminho crítico e gargalo sem simular todas as requisições; oracle avalia os nove candidatos e é a referência. Não assumimos que IA seja melhor.

## 3. Escreva a hipótese

Qual técnica você espera que tenha menor regret? A maior acurácia significa menor regret? O que pode acontecer com a IA quando as capacidades da infraestrutura mudam? Anote antes de rodar.

## 4. Execute a campanha

```bash
python -m experiments.E03_learning.study --depths 4 8 --timing --out study_outputs/e03/base
```

162 grupos × 6 contextos: 108 grupos de desenvolvimento, 54 de teste nominal e os mesmos 54 sob perfil stress (1.296 avaliações de cenário no total, cada uma com nove candidatos). Os três folds internos nunca dividem um grafo entre treino e validação. Escolhemos profundidade por acurácia para classificadores e regret para regressão usando somente validação; depois treinamos com todo o desenvolvimento. Não modifique profundidades após inspecionar o teste. O stress não é usado no treinamento.

## 5. Interprete as saídas

- splits.csv: verifique a separação de grupos em cada fold.
- validation.csv: compare profundidades 4 e 8 sem usar teste para escolher.
- dataset.csv: atributos, rótulo e latência de cada candidato.
- predictions.csv: decisões de cada método nos dois perfis.
- summary.csv: acurácia, regret médio/P95/máximo, latência, tráfego, número de grupos e inviabilidade.
- paired_ci.csv: diferença de regret frente a fixed e deterministic, em pontos percentuais, bootstrap de grupos; negativo favorece a IA. Intervalos exploratórios.
- decision_cost.csv e training_cost.csv: tempos reais no seu computador, em ms. Compare só no mesmo host. Não são latência da aplicação e não devem ser comparados entre notebooks.
- tree_rules.txt: regras da árvore; os gráficos *_regret.png resumem os dois testes.

## 6. Interprete e entregue

1. Mostre seu exemplo manual e hipótese. Explique por que dividir por grupos evita vazamento de dados.
2. Em validation.csv, compare as duas profundidades; explique a seleção de cada modelo.
3. Em summary.csv, o ranking por acurácia coincide com o ranking por regret? Compare classificação, regressão e baselines, sem ocultar resultados negativos.
4. Escolha uma previsão errada e recalcule o regret usando predictions.csv. Interprete uma regra de tree_rules.txt.
5. Compare nominal e stress, consulte paired_ci.csv e explique o que podemos ou não concluir sobre generalização. Compare o custo de decisão no mesmo host e discuta se compensa usar IA.

Entregue a pasta completa, comandos, gráficos e respostas (5–10 linhas por questão). Não é necessário redigir o artigo. O [exercício v1](../../training/README.md) permanece disponível, mas não repita seleção usando os rótulos do teste.

# Aula prática 3 — IA para ajudar a decidir

**Objetivo:** compreender como a IA aprende a escolher estratégias e como avaliamos se ela realmente ajudou. Não é necessário criar outro modelo.

## Passo 0 — Preparação

Leia [CONCEPTS.md](CONCEPTS.md), sobretudo as seções 4–7, e siga o [tutorial geral](README.md).

## Passo 1 — Entenda a tarefa

Temos dois problemas de aprendizado. E2 sugere qual candidato simular primeiro. E3 decide se devemos investigar apenas alocação ou agrupamento e alocação. Em E3, as features incluem o número de funções, arestas, proporção de cadeias agrupáveis, capacidades e carga. O rótulo vem dos resultados das duas estratégias (menor J=L+T). No treino mostramos exemplos; na validação escolhemos a configuração do modelo; no teste avaliamos sem mudar a escolha.

Exemplo resolvido: dez exemplos de validação, todos com rótulo "conjunta". Uma regra que sempre escolhe conjunta acerta 10/10. Isso não demonstra que sabe reconhecer quando apenas alocar seria melhor. Este exemplo é hipotético. Vamos verificar a distribuição real.

## Passo 2 — Veja os dados, a árvore e o DAG

```powershell
.\.venv\Scripts\python.exe -m students.learning_visual --results study_outputs/student_inputs/IoTinuumSim_v3_e3.zip --out study_outputs/ana_figuras
.\.venv\Scripts\python.exe -m students.visual --mode e3 --archive study_outputs/student_inputs/SyntheticWorkflows.zip --results study_outputs/student_inputs/IoTinuumSim_v3_e3.zip --out study_outputs/ana_dag
```

Abra label_balance.png. Compare a quantidade de exemplos de cada classe. Abra decision_tree.png: cada caixa interna tem uma pergunta (feature e limiar); esquerda significa verdadeiro, direita falso; as folhas mostram a classe prevista. A árvore foi reconstruída com os rótulos de treino arquivados e a profundidade escolhida na validação original. tree_reconstruction.csv confronta as escolhas com as arquivadas. Versões de biblioteca podem alterar a reconstrução; não use essa figura como prova de identidade do modelo original. O DAG em dag_teste.png mostra uma aplicação original de teste, não uma predição da árvore.

## Passo 3 — Compare os métodos

```powershell
.\.venv\Scripts\python.exe -m students.ana --results study_outputs/student_inputs/IoTinuumSim_v3_e3.zip --e2 study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/ana_analysis
```

Abra quality.png e management.png. Menor é melhor em ambos, mas são medidas diferentes. Em methods.csv há regret, tempo de seleção, tempo total e simulações. Em choices_by_graph.csv, distinct_choices=1 significa que o método escolheu a mesma estratégia em todos os contextos daquele grafo.

Exemplo resolvido: se o melhor candidato de ambos os conjuntos vale 100 ms e o melhor da estratégia escolhida vale 110 ms, regret da união=10%. Se o limite inferior do conjunto escolhido também é 110 ms, a busca é exata naquele conjunto, embora o regret da união não seja zero. A IA pode escolher o conjunto errado sem invalidar a garantia local.

Em e2_budget.csv, budget indica quantas avaliações podemos executar. certificate_pct é a porcentagem de buscas que atingem a tolerância de 5%; mean_regret_pct compara a escolha com o ótimo conhecido offline. Não são a mesma métrica (veja o exemplo de gap em CONCEPTS.md).

## Passo 4 — Registre o que aprendeu

1. Conte os rótulos de treino e validação em label_balance.csv. Se uma regra sempre escolhesse conjunta, quantos casos de validação acertaria?
2. Compare random_forest e always_joint em methods.csv. Qual apresentou menor regret, menor tempo e menos simulações? Escreva os números, mesmo se cada métrica favorecer um método diferente.
3. Escolha um grafo em choices_by_graph.csv e explique o que distinct_choices mostra. Em e2_budget.csv, escolha progressive e compare regret e taxa de certificado nos budgets 1 e 5.

Escreva 150–250 palavras: qual era o objetivo da IA, o que os números mostram, uma hipótese para explicar o resultado e uma limitação. Não é necessário encontrar uma nova feature nem melhorar a IA. Cinco grafos de teste não permitem concluir que toda IA é inferior. A coordenação integrará a análise após sua revisão.

## Passo 5 — Reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m certified.gate_e3 --quick --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/ana_repro
.\.venv\Scripts\python.exe -m students.ana --results study_outputs/ana_repro --out study_outputs/ana_repro_analysis
```

Este piloto usa menos contextos, cap32 e 12 árvores. Serve para aprender como treinar e testar, não reproduz numericamente a campanha completa. Não ajuste modelos com dados de teste. Leitura complementar: Rice (https://doi.org/10.1016/S0065-2458(08)60520-3) e [Gate E3](../certified/GATE_E3.md). Envie respostas, parágrafo, figuras, CSVs e declaração de eventual uso de IA privadamente.

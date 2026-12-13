# Experimento 3 — IA para ajudar a decidir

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

Abra quality.png e management.png. Menor é melhor em ambos, mas são medidas diferentes. Os gráficos mostram a perda de qualidade (regret) e o tempo total de decisão. A barra menor é melhor em cada gráfico. As tabelas methods.csv e choices_by_graph.csv estão disponíveis para aprofundamento opcional; não é necessário examiná-las para a entrega.

Exemplo resolvido: se o melhor candidato de ambos os conjuntos vale 100 ms e o melhor da estratégia escolhida vale 110 ms, regret da união=10%. Se o limite inferior do conjunto escolhido também é 110 ms, a busca é exata naquele conjunto, embora o regret da união não seja zero. A IA pode escolher o conjunto errado sem invalidar a garantia local.

Para aprofundamento opcional, em e2_budget.csv, budget indica quantas avaliações podemos executar. certificate_pct é a porcentagem de buscas que atingem a tolerância de 5%; mean_regret_pct compara a escolha com o ótimo conhecido offline. Não são a mesma métrica (veja o exemplo de gap em CONCEPTS.md).

## Passo 4 — Observações do experimento

Abra os gráficos e responda em uma ou duas frases por pergunta:

1. No gráfico label_balance.png, a validação contém exemplos das duas estratégias ou apenas de uma? Observe as cores e a legenda.
2. Compare quality.png e management.png. A Random Forest foi melhor que always_joint (sempre otimização conjunta) nos dois gráficos? Lembre-se: barras menores indicam melhores resultados.
3. Você acha que precisamos testar a qualidade e o tempo de execução de uma IA antes de utilizá-la? Explique com suas palavras, considerando o que observou.

**Entrega:** escolha um dos gráficos e escreva aproximadamente 100–150 palavras explicando o objetivo da IA neste experimento, o que você observou e o que aprendeu. Aproveite as respostas acima. Não é necessário entender toda a árvore de decisão, calcular regret, ler CSVs ou propor um modelo novo. Se citar números, confira-os nos resultados. A conclusão se limita aos métodos e cenários testados, não à IA em geral.

Modelo para começar: "Neste experimento, utilizamos aprendizado de máquina para ajudar a selecionar estratégias. O gráfico ... mostra ... . Ao comparar os métodos, observei ... . Isso me fez perceber que ... . Uma limitação do estudo é ... ."

## Passo 5 — Reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m certified.gate_e3 --quick --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/ana_repro
.\.venv\Scripts\python.exe -m students.ana --results study_outputs/ana_repro --out study_outputs/ana_repro_analysis
```

Este piloto usa menos contextos, cap32 e 12 árvores. Serve para aprender como treinar e testar, não reproduz numericamente a campanha completa. Não ajuste modelos com dados de teste. Leitura complementar: Rice (https://doi.org/10.1016/S0065-2458(08)60520-3) e [Gate E3](../certified/GATE_E3.md). Envie as três respostas, o pequeno texto e o gráfico escolhido, com declaração de eventual uso de IA, privadamente.

# Experimento 3 — IA para ajudar a decidir

**Objetivo científico:** investigar se modelos de aprendizado de máquina podem melhorar a tomada de decisão no gerenciamento de aplicações, considerando a qualidade dos planos escolhidos e o custo computacional da própria IA.

## Passo 0 — Preparação

Leia [CONCEPTS.md](CONCEPTS.md), sobretudo as seções 4–7, e siga o [tutorial geral](README.md).

## Passo 1 — Entenda a tarefa

Temos dois problemas de aprendizado. E2 sugere qual candidato simular primeiro. E3 decide se devemos investigar apenas alocação ou agrupamento e alocação. Em E3, as features incluem o número de funções, arestas, proporção de cadeias agrupáveis, capacidades e carga. O rótulo vem dos resultados das duas estratégias (menor J=L+T). No treino mostramos exemplos; na validação escolhemos a configuração do modelo; no teste avaliamos sem mudar a escolha.

Exemplo didático: a validação serve para selecionar configurações de um modelo antes do teste. A distribuição dos exemplos disponíveis influencia o que pode ser avaliado nessa etapa. Uma regra pode obter boa qualidade de validação mesmo sem aprender um comportamento suficientemente variado. O gráfico de distribuição permite examinar essa característica dos dados reais.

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

### Metodologia e interpretação

O estudo utiliza o dataset KIOS com 25 workflows sintéticos. Os experimentos de aprendizado separam os workflows em 15 para treinamento, 5 para validação e 5 para teste, evitando que o mesmo grafo apareça nos três conjuntos. O E2 aprende a priorizar um candidato em uma busca matemática. O modelo de Random Forest aprende a corrigir uma estimativa analítica de latência usando resultados simulados. O E3 aprende a escolher entre dois espaços de busca: apenas alocação ou agrupamento e alocação conjunta. As duas escolhas usam a mesma busca certificada. No E3, comparamos duas regras fixas (sempre alocação, sempre conjunta), uma heurística, uma árvore de decisão e uma Random Forest. A floresta do E3 estima benefício e custo relativos da escolha conjunta; a árvore classifica qual estratégia deve ser escolhida.

O E3 possui 60 contextos de treinamento, 20 de validação e 40 de teste. Os 40 contextos representam cinco grafos em diferentes condições, não 40 aplicações independentes. A validação seleciona os parâmetros dos modelos usando o critério de custo da decisão; o teste não deve ser usado para ajustá-los. O gráfico label_balance.png mostra quantos exemplos foram rotulados com cada estratégia preferível em treino e validação. O DAG mostra uma das aplicações. A árvore reconstruída permite visualizar como características disponíveis antes da otimização são usadas para fazer a escolha; não é um modelo histórico serializado, e a reconstrução pode variar com a versão da biblioteca.

Os gráficos quality.png e management.png apresentam dimensões distintas do desempenho. O primeiro mede a perda relativa de latência frente ao melhor candidato conhecido na união dos dois conjuntos (regret); o segundo apresenta o tempo mediano total da tomada de decisão, incluindo seleção, geração e busca. Menor é melhor em ambos. Uma escolha com pouca perda pode ter custo computacional alto, ou vice-versa. Um método pode encontrar o ótimo de seu conjunto e ainda não encontrar o melhor candidato da união. A garantia matemática da busca é local ao conjunto escolhido, e não depende da IA. O E2 fornece adicionalmente resultados sob diferentes orçamentos de simulações e metas de certificação. As tabelas detalhadas permitem explorar esses aspectos, mas os gráficos são suficientes para uma primeira análise.

A avaliação é exploratória: o número de grafos de teste é pequeno, o corpus já foi utilizado no desenvolvimento e os tempos dependem do computador. A comparação não determina se qualquer IA seria superior ou inferior em outros problemas.

## Passo 4 — Análise e descrição dos resultados

Explore o material de aprendizado, os gráficos de qualidade e tempo de decisão e, se desejar, a árvore reconstruída. Selecione livremente os comportamentos que lhe chamarem atenção e relacione-os ao objetivo de utilizar IA para apoiar a busca. Você pode discutir diferenças entre métodos, características dos dados, custos ou situações inesperadas, sem obrigação de abordar todos os resultados.

**Contribuição solicitada:** escreva uma breve discussão dos resultados em texto corrido, acompanhada de uma ou mais figuras de sua escolha. Aproximadamente um ou dois parágrafos são suficientes, sem tamanho obrigatório. Descreva o que os resultados indicam e, se houver uma explicação possível, diferencie hipótese de evidência. Não é necessário interpretar cada nó da árvore, calcular regret, examinar todos os CSVs ou desenvolver outro modelo. A discussão pode incluir dúvidas ou propostas de investigação futura, desde que fundamentadas no material. Não existe uma conclusão positiva ou negativa exigida. A coordenação discutirá sua análise e integrará as contribuições efetivas ao manuscrito.

## Passo 5 — Reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m certified.gate_e3 --quick --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/ana_repro
.\.venv\Scripts\python.exe -m students.ana --results study_outputs/ana_repro --out study_outputs/ana_repro_analysis
```

Este piloto usa menos contextos, cap32 e 12 árvores. Serve para aprender como treinar e testar, não reproduz numericamente a campanha completa. Não ajuste modelos com dados de teste. Leitura complementar: Rice (https://doi.org/10.1016/S0065-2458(08)60520-3) e [Gate E3](../certified/GATE_E3.md). Envie a discussão e as figuras escolhidas privadamente, informando se utilizou os materiais pré-gerados ou executou os scripts e declarando eventual auxílio de IA.

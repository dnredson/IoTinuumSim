# Experimento 2 — Alocação e custo da decisão

**Objetivo científico:** investigar o custo-benefício de otimizar conjuntamente agrupamento e alocação de funções, comparando a latência simulada das aplicações e o tempo computacional necessário para encontrar uma configuração.

## Passo 0 — Preparação

Leia [CONCEPTS.md](CONCEPTS.md), seções 1–5, e siga o [tutorial geral](README.md).

## Passo 1 — Entenda as quatro estratégias

A configuração fixa usa uma alocação inicial. Agrupamento com alocação fixa permite juntar funções sem mudar seus dispositivos. Apenas alocação investiga outras alocações sem agrupar. A otimização conjunta investiga agrupamentos e alocações. As duas últimas usam o mesmo limite de 128 candidatos, mas conjuntos diferentes. Não há garantia de que o conjunto da otimização conjunta contenha o melhor plano da alocação isolada.

Exemplo resolvido, hipotético:
- Apenas alocação: L=100 ms, T=10 ms.
- Conjunta: L=80 ms, T=60 ms.

Ganho=20%, custo adicional=50 ms. Se J=L+T, os valores são 110 e 140: a conjunta não compensa nesse critério. Se distribuirmos o custo da decisão por H=10, J=L+T/H dá 101 e 86: a conclusão muda. O limiar H=50/20=2,5; para ganho estrito precisamos H>2,5. É uma convenção de contabilização, não tempo de execução de requisições concorrentes.

## Passo 2 — Veja os planos nos DAGs

```powershell
.\.venv\Scripts\python.exe -m students.visual --archive study_outputs/student_inputs/SyntheticWorkflows.zip --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/figuras_e1
```

Abra alocacao_melhora.png e alocacao_piora.png, quando existirem. As figuras mostram dois planos reais da campanha, escolhidos pelo menor resultado de cada conjunto. Cores representam dispositivos; caixas agrupam funções. Confira alocacao_exemplos.csv para identificar o workflow, o candidato e as duas métricas. Aqui tanto agrupamento quanto alocação podem mudar, então não atribua a diferença a apenas um deles.

## Passo 3 — Analise o custo-benefício

```powershell
.\.venv\Scripts\python.exe -m students.nicolas analyze --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/nicolas_analysis
```

Abra tradeoff.png. Cada ponto representa um contexto. Acima de zero no eixo vertical há ganho de latência; à esquerda de zero no eixo horizontal há menor custo de decisão. O quadrante superior esquerdo melhora ambos. O inferior direito piora ambos. Os demais têm um trade-off.

As tabelas tradeoff.csv e by_workflow.csv contêm os valores numéricos e os indicadores de contabilização, para aprofundamento opcional. Não é necessário abrir esses arquivos nem calcular índices para a entrega. A mediana de T vem de três repetições, não de três aplicações diferentes.

### Metodologia e interpretação

O E1 compara as quatro estratégias em 100 contextos: 25 workflows KIOS, dois intervalos entre chegadas (0,1 e 1 vez a soma dos tempos de execução de referência na Cloud), dois tamanhos de lote (6 e 24), configuração C1 e taxas de rede no ponto médio dos intervalos originais. Um contexto reúne uma aplicação e condições de operação. A infraestrutura possui seis dispositivos heterogêneos; nem toda função pode executar em qualquer dispositivo. A busca gera um conjunto finito de planos elegíveis e procura o que minimiza a latência média simulada. A busca certificada utiliza limites inferiores para evitar simulações desnecessárias, preservando o ótimo do conjunto gerado. Isso não garante o ótimo global entre todas as alocações possíveis.

Para avaliar custo-benefício, registramos duas medidas distintas: a latência média simulada L, que representa o desempenho da aplicação no modelo, e o tempo de gerenciamento T, medido no computador durante a geração e busca dos planos. T é resumido pela mediana de três repetições técnicas por contexto e estratégia. O gráfico tradeoff.png compara otimização conjunta e alocação isolada. O eixo vertical expressa o ganho percentual de latência em relação à alocação isolada; o horizontal expressa a diferença de tempo de gerenciamento em milissegundos. Pontos acima de zero representam redução de latência, enquanto pontos à esquerda de zero representam redução do custo de decisão. Cada combinação de sinais tem um significado diferente, e as magnitudes também importam. Os DAGs ilustram planos efetivamente encontrados, identificados nas tabelas auxiliares.

O indicador J=L+T (ou L+T/H, para uma convenção de amortização) é uma maneira explícita de contabilizar os dois custos, não uma medição física de tempo ponta a ponta. Os scripts guardam os valores para aprofundamento. Como as estratégias investigam conjuntos diferentes de candidatos, não podemos atribuir toda a diferença observada exclusivamente ao agrupamento.

## Passo 4 — Análise e descrição dos resultados

Explore as figuras dos planos e o gráfico de custo-benefício. Descreva os comportamentos que considerar relevantes para compreender quando a otimização conjunta pode ser interessante, incluindo eventualmente situações nas quais os custos e benefícios apontam em direções diferentes. A escolha dos exemplos e a interpretação ficam a seu critério.

**Contribuição solicitada:** produza uma breve discussão dos resultados em texto corrido, acompanhada de uma ou mais figuras escolhidas por você. Aproximadamente um ou dois parágrafos são suficientes, sem tamanho obrigatório. Relacione sua interpretação às evidências disponíveis e distinga o desempenho da aplicação do esforço de encontrar um plano. Se houver uma possível explicação para um comportamento, apresente-a como hipótese. Não é necessário recalcular índices, analisar todos os CSVs ou demonstrar a formulação matemática. Uma dúvida fundamentada ou uma limitação observada também é uma contribuição útil. A coordenação discutirá sua análise e integrará as contribuições efetivas ao manuscrito.

## Passo 5 — Reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m students.nicolas reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/nicolas_repro
.\.venv\Scripts\python.exe -m students.nicolas analyze --results study_outputs/nicolas_repro --out study_outputs/nicolas_repro_analysis
```

Reexecuta 12 contextos de 10_1, 30_1 e 50_1. Compare latências nos mesmos contextos, não tempos absolutos de computadores diferentes. Leitura complementar: HEFT (https://doi.org/10.1109/71.993206), Costless (https://doi.org/10.1109/SEC.2018.00029) e [escopo](../certified/WGRS_SCOPE.md). Envie a discussão e as figuras escolhidas privadamente, informando se utilizou os materiais pré-gerados ou executou os scripts e declarando eventual auxílio de IA.

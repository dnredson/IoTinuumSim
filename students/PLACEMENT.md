# Aula prática 2 — Alocação e custo da decisão

**Objetivo:** entender quando investir tempo escolhendo um plano pode melhorar a execução da aplicação. Não é necessário implementar uma heurística ou provar os limites.

## Passo 0 — Preparação

Leia [CONCEPTS.md](CONCEPTS.md), seções 1–5, e siga o [tutorial geral](README.md).

## Passo 1 — Entenda as quatro estratégias

A configuração fixa usa uma alocação inicial. Agrupamento com alocação fixa permite juntar funções sem mudar seus dispositivos. Apenas alocação investiga outras alocações sem agrupar. A otimização conjunta investiga agrupamentos e alocações. Os dois últimos usam o mesmo limite de 128 candidatos, mas conjuntos diferentes. Não há garantia de que o conjunto conjunto contenha o melhor plano do outro.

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

tradeoff.csv tem L e T em ms para cada estratégia. joint_preferred_h1 compara J=L+T; joint_preferred_hbatch usa H=tamanho do lote. by_workflow.csv resume os contextos do mesmo DAG. A mediana de T vem de três repetições, não de três aplicações diferentes.

## Passo 4 — Sua interpretação

1. Na figura favorável, indique uma função cujo dispositivo mudou, se houver. Quantos serviços há em cada plano?
2. Use alocacao_exemplos.csv ou tradeoff.csv para refazer o ganho de latência e o custo adicional de um caso favorável e um desfavorável.
3. Compare joint_preferred_h1 com joint_preferred_hbatch. Encontre um contexto em que a decisão muda, ou registre que não mudou nos casos examinados. Explique com os números.

Escreva 150–250 palavras: o problema, dois resultados numéricos, sua interpretação e uma limitação. Não confunda o custo de procurar um plano com a latência simulada da aplicação, nem afirme ótimo global. A coordenação integrará o texto depois de sua revisão.

## Passo 5 — Reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m students.nicolas reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/nicolas_repro
.\.venv\Scripts\python.exe -m students.nicolas analyze --results study_outputs/nicolas_repro --out study_outputs/nicolas_repro_analysis
```

Reexecuta 12 contextos de 10_1, 30_1 e 50_1. Compare latências nos mesmos contextos, não tempos absolutos de computadores diferentes. Leitura complementar: HEFT (https://doi.org/10.1109/71.993206), Costless (https://doi.org/10.1109/SEC.2018.00029) e [escopo](../certified/WGRS_SCOPE.md). Entregue respostas, parágrafo, figuras, CSVs e declaração de eventual uso de IA privadamente.

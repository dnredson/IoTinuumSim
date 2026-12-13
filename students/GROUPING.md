# Experimento 1 — Agrupamento de funções

**Objetivo científico:** investigar como o agrupamento de funções altera a latência de execução de aplicações representadas por DAGs, mantendo fixa a alocação de cada função. O agrupamento é representado no simulador, não por um compilador FaaS real.

## Passo 0 — Preparação

Leia [CONCEPTS.md](CONCEPTS.md), seções 1–5, e siga a instalação do [tutorial geral](README.md). Os arquivos devem estar em study_outputs/student_inputs.

## Passo 1 — Entenda o que estamos comparando

Imagine A → B → C. Se B só depende de A e A só alimenta B, podemos testar a junção de A e B em um serviço, se houver um dispositivo que suporte as duas. Se A também alimenta D, essa contração não está permitida pela regra atual. Se A e B já estavam no mesmo dispositivo, não existia uma transmissão de rede entre elas a economizar. O efeito pode vir da forma como as filas e a CPU são ocupadas. Isso é uma hipótese sobre o modelo, não uma medição física.

Exemplo resolvido: sem agrupamento 120 ms, agrupado 100 ms, mesmas alocações. Ganho=100×(120-100)/120=16,67%. Se o resultado agrupado fosse 132 ms, ganho=-10%. Portanto agrupar nem sempre melhora.

## Passo 2 — Observe DAGs reais, sem desenhar manualmente

```powershell
.\.venv\Scripts\python.exe -m students.visual --archive study_outputs/student_inputs/SyntheticWorkflows.zip --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/figuras_e1
```

Este comando lê os DAGs originais do KIOS e as alocações já registradas, sem rodar novas simulações. Abra agrupamento_melhora.png, agrupamento_piora.png e agrupamento_empate.png, quando existirem. As cores indicam dispositivos, as caixas mostram funções ou serviços, e as setas mostram dependências. A numeração visual F1...Fn equivale aos IDs Python 0...n-1.

As figuras representam a mesma aplicação antes e depois da contração de funções em serviços. Uma caixa com vários identificadores corresponde a um serviço agrupado; a cor permite acompanhar o dispositivo de execução de cada função. O título informa o ganho percentual de latência. A tabela agrupamento_exemplos.csv registra o candidato e o contexto de origem para consulta opcional. As figuras são produzidas automaticamente.

## Passo 3 — Veja os resultados completos

```powershell
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/gabriel_analysis
```

Abra grouping_effect.png. Cada barra representa um tamanho de aplicação. A legenda indica as comparações que melhoraram, empataram ou pioraram. O gráfico mostra a frequência desses resultados, não a magnitude dos ganhos. Cada par mantém os dispositivos das funções constantes. As tabelas by_size.csv e matched_pairs.csv guardam os números para consulta opcional; não é necessário calcular nada manualmente.

### Metodologia e interpretação

A campanha utiliza 25 workflows sintéticos do dataset KIOS, com 10, 20, 30, 40 ou 50 funções. Para cada workflow, avaliamos quatro contextos: duas intensidades de chegada de requisições e dois tamanhos de lote (6 e 24), na configuração C1 e com taxas de rede fixadas no ponto médio do intervalo original. No E1, a busca conjunta investiga até 128 planos por contexto, variando agrupamento e alocação. Para cada plano agrupado, reconstruímos uma versão com todas as funções separadas, mantendo exatamente o dispositivo de cada função. As duas versões passam pelo mesmo simulador e são comparadas. Assim isolamos o efeito do agrupamento para aquelas alocações, sem confundi-lo com uma troca de dispositivo.

O resultado de cada simulação é a latência média de resposta do lote. O ganho percentual compara a versão agrupada com a versão separada; valor positivo significa menor latência, negativo significa maior latência e zero indica empate. A frequência desses resultados aparece no gráfico grouping_effect.png por tamanho de aplicação. Um tamanho pode ter muitas melhoras pequenas e poucas perdas grandes; o gráfico de frequências sozinho não mede a magnitude. Os DAGs permitem examinar exemplos concretos selecionados da campanha, enquanto as tabelas detalhadas preservam todos os pares. O experimento não mede overhead real de invocação, compilação ou implantação. Como as funções conservam os dispositivos, não devemos atribuir automaticamente diferenças à economia de rede. Alterações na granularidade do escalonamento e nas filas são explicações possíveis, não causas comprovadas.

## Passo 4 — Análise e descrição dos resultados

Explore os DAGs e o gráfico de agrupamento, relacionando a organização dos serviços às diferenças observadas na latência. Selecione livremente os resultados que considerar mais interessantes ou inesperados, incluindo padrões, diferenças ou semelhanças entre os casos. A intenção é contribuir com uma leitura própria dos resultados, não reproduzir uma conclusão previamente definida.

**Contribuição solicitada:** escreva uma breve discussão dos resultados, em texto corrido, acompanhada de uma ou mais figuras de sua escolha. Aproximadamente um ou dois parágrafos são suficientes; não há tamanho obrigatório. Contextualize o que foi comparado e descreva as evidências que sustentam sua interpretação. Quando possível, indique valores e uma hipótese explicativa, distinguindo-a do que foi efetivamente observado. Não é necessário calcular métricas manualmente, programar ou examinar todos os CSVs. Se uma observação suscitar uma dúvida interessante, ela também pode fazer parte da discussão. A coordenação discutirá a análise com você e integrará as contribuições efetivas ao manuscrito.

## Passo 5 — Se quiser aprofundar: reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m students.gabriel reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/gabriel_repro
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/gabriel_repro --out study_outputs/gabriel_repro_analysis
```

Reexecuta 8 contextos dos workflows 10_1 e 30_1, com o protocolo congelado. Compare somente contextos iguais; tempos de gerenciamento variam entre hosts. Não precisa executar a campanha completa.

Leitura complementar: Costless (https://doi.org/10.1109/SEC.2018.00029) e Fusionize (https://arxiv.org/abs/2204.11533). Envie a discussão e as figuras escolhidas privadamente, informando se utilizou os materiais pré-gerados ou executou os scripts e declarando eventual auxílio de IA. Não se exige uma conclusão favorável ao agrupamento.

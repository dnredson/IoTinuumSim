# Aula prática 1 — Agrupamento de funções

**Objetivo:** aprender o que é um DAG, como podemos agrupar funções e como avaliar o efeito do agrupamento. Não precisamos implementar um compilador novo.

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

Abra agrupamento_exemplos.csv para saber qual candidato e contexto geraram cada figura. Compare o número de caixas antes/depois e confira se as funções conservaram a cor do dispositivo. A figura já está pronta; não precisa desenhar nada.

## Passo 3 — Veja os resultados completos

```powershell
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/gabriel_analysis
```

Abra grouping_effect.png e by_size.csv. O gráfico mostra a fração de pares com ganho, empate e perda, não o tamanho dos ganhos. Por isso há colunas gain_gt_1pct e loss_gt_1pct. A tabela matched_pairs.csv guarda as comparações individuais. Cada par mantém os dispositivos das funções constantes. Os pares não são aplicações independentes.

## Passo 4 — Registre sua interpretação

Responda com frases curtas:
1. Em uma figura, quantas funções existiam e quantos serviços restaram? Cite duas funções que foram agrupadas. Elas mudaram de dispositivo?
2. Escolha o caso de melhora ou piora. Use o CSV da figura para converter os ticks em latência média e calcular o ganho. Compare com gain_pct.
3. Em by_size.csv, encontre um tamanho com melhora e piora. Quantas comparações ultrapassam 1% de ganho ou perda? Qual cuidado devemos ter com diferenças muito pequenas?

Depois escreva um parágrafo de 150–250 palavras: o que foi comparado, o que você observou com números, uma explicação possível e uma limitação. Não conclua que houve economia de rede quando os dispositivos não mudaram. A coordenação integrará a análise ao artigo depois da sua revisão.

## Passo 5 — Se quiser aprofundar: reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m students.gabriel reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/gabriel_repro
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/gabriel_repro --out study_outputs/gabriel_repro_analysis
```

Reexecuta 8 contextos dos workflows 10_1 e 30_1, com o protocolo congelado. Compare somente contextos iguais; tempos de gerenciamento variam entre hosts. Não precisa executar a campanha completa.

Leitura complementar: Costless (https://doi.org/10.1109/SEC.2018.00029) e Fusionize (https://arxiv.org/abs/2204.11533). Envie respostas, parágrafo, figuras, CSVs e registro de eventual uso de IA privadamente. O objetivo é aprender a explicar os resultados, não encontrar uma conclusão positiva.

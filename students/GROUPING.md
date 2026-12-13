# Experimento 1 — Agrupamento de funções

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

Abra grouping_effect.png. Cada barra representa um tamanho de aplicação. A legenda indica as comparações que melhoraram, empataram ou pioraram. O gráfico mostra a frequência desses resultados, não a magnitude dos ganhos. Cada par mantém os dispositivos das funções constantes. As tabelas by_size.csv e matched_pairs.csv guardam os números para consulta opcional; não é necessário calcular nada manualmente.

## Passo 4 — Observações do experimento

Abra as figuras e responda em uma ou duas frases por pergunta:

1. Observando as figuras antes e depois do agrupamento, o que mudou na organização da aplicação? (Dica: observe as caixas.)
2. Olhando o gráfico grouping_effect.png, agrupar funções sempre melhorou a latência? (Dica: observe as cores da legenda.)
3. Por que você acha que juntar funções em um serviço pode ser interessante para uma aplicação? Pense no exemplo do Passo 1. Pode levantar uma hipótese, não é preciso provar.

**Entrega:** escolha uma figura que chamou sua atenção e escreva um pequeno texto de aproximadamente 100–150 palavras, contando o objetivo do experimento, o que você observou e o que aprendeu. Você pode aproveitar as respostas acima no texto. Não é necessário contar nós, converter ticks, recalcular porcentagens, programar ou abrir CSVs. Se citar um número, confira-o na figura ou tabela. Lembre-se de que é uma simulação, e não uma medição de um compilador real.

Modelo para começar (complete com suas observações): "Neste experimento, investigamos o agrupamento de funções de uma aplicação. A figura ... mostra ... . No gráfico, observei ... . Isso sugere que ... . Uma limitação do estudo é ... ."

## Passo 5 — Se quiser aprofundar: reprodução opcional

```powershell
.\.venv\Scripts\python.exe -m students.gabriel reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/gabriel_repro
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/gabriel_repro --out study_outputs/gabriel_repro_analysis
```

Reexecuta 8 contextos dos workflows 10_1 e 30_1, com o protocolo congelado. Compare somente contextos iguais; tempos de gerenciamento variam entre hosts. Não precisa executar a campanha completa.

Leitura complementar: Costless (https://doi.org/10.1109/SEC.2018.00029) e Fusionize (https://arxiv.org/abs/2204.11533). Envie as três respostas, o pequeno texto e a figura escolhida, com declaração de eventual uso de IA, privadamente. O objetivo é aprender a explicar os resultados, não encontrar uma conclusão positiva.

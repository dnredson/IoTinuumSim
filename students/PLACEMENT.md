# Atividade 2 — Alocação e custo da decisão

**Pergunta:** quando vale a pena otimizar agrupamento e alocação juntos em vez de apenas alocar funções individuais?

Escolher um plano é como comparar rotas antes de sair de casa. Uma rota melhor pode compensar o tempo de comparação, mas nem sempre. Aqui L é a latência média simulada, T é o tempo medido da decisão. A busca certificada encontra o ótimo de um conjunto explícito de candidatos, não de todas as configurações possíveis.

Leia HEFT (https://doi.org/10.1109/71.993206), Costless (https://doi.org/10.1109/SEC.2018.00029) e a seção de certificação do [escopo](../certified/WGRS_SCOPE.md). Não é preciso provar os teoremas.

## 1. Analisar a campanha

```powershell
.\.venv\Scripts\python.exe -m students.nicolas analyze --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/nicolas_analysis
```

Abra tradeoff.png e tradeoff.csv. Cada ponto representa um contexto, com mediana das repetições temporais por estratégia. Ganho = 100*(L_alocação-L_conjunta)/L_alocação. Custo adicional = T_conjunta-T_alocação. Quadrante superior esquerdo melhora ambos. O indicador J=L+T/H, H=1 ou tamanho do lote, é uma convenção de contabilização, não tempo físico de conclusão de requisições concorrentes. break_even_H é o limiar contínuo para ganhos positivos de latência; H deve ser estritamente maior que o limiar para compensar custo positivo.

## 2. Reproduzir um recorte

```powershell
.\.venv\Scripts\python.exe -m students.nicolas reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/nicolas_repro
.\.venv\Scripts\python.exe -m students.nicolas analyze --results study_outputs/nicolas_repro --out study_outputs/nicolas_repro_analysis
```

Workflows 10_1, 30_1, 50_1, C1, midpoint, dois intervalos, lotes 6/24, cap128, três repetições: 12 contextos. Compare latências com os mesmos contextos originais e explique variação de tempo de gerenciamento entre hosts.

## 3. Sua contribuição

1. Explique as quatro estratégias E1 (fixa, agrupamento com alocação fixa, apenas alocação, conjunta). O cap é igual para os dois últimos, mas os conjuntos não são aninhados.
2. Escolha dois pontos do gráfico: um favorável e outro desfavorável à otimização conjunta. Recalcule ganho e custo com os valores originais.
3. Compare os indicadores H=1 e H=lote. Explique quando a conclusão muda; se não mudar, registre isso.
4. Explique em 300–500 palavras as condições observadas, incluindo um resultado negativo e a distinção entre latência simulada e custo medido. Use by_workflow.csv para não tratar 100 contextos como 100 grafos independentes.

Entrega: tabela com dois casos, gráfico, texto próprio e reprodução (ou registro de impedimento).

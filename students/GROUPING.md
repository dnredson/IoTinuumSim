# Atividade 1 — Agrupamento de funções

**Pergunta:** quando agrupar funções beneficia a latência, mantendo a alocação constante?

Imagine duas tarefas A → B que já executam no mesmo computador. Transformá-las em um único serviço não economiza uma transmissão de rede que não existia. Pode mudar a ordem de entrada na fila e a ocupação do núcleo. Se A também alimenta C, agrupá-la com B pode remover possibilidades de paralelismo. O modelo aceita somente cadeias não ramificadas, com dispositivo elegível para todo o grupo. Não implementamos compilação FaaS real.

Leia Costless (https://doi.org/10.1109/SEC.2018.00029) e Fusionize (https://arxiv.org/abs/2204.11533), ao menos a descrição da proposta. Explique em suas palavras o propósito do agrupamento.

## 1. Analisar resultados existentes

```powershell
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/gabriel_analysis
```

Abra grouping_effect.png, by_size.csv e examples.csv. matched_pairs.csv liga os pares do E1 aos grupos e dispositivos originais. IDs de funções/dispositivos são base zero. Ticks são microssegundos de soma das respostas; o script divide pelo número de requisições e por 1000 para obter média em ms. Ganho positivo significa menor latência agrupada.

## 2. Reproduzir um recorte

```powershell
.\.venv\Scripts\python.exe -m students.gabriel reproduce --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/gabriel_repro
.\.venv\Scripts\python.exe -m students.gabriel analyze --results study_outputs/gabriel_repro --out study_outputs/gabriel_repro_analysis
```

Workflows 10_1 e 30_1, C1, banda midpoint, intervalos .1/1, lotes 6/24, cap128 e três repetições: 8 contextos do E1. Compare os ganhos simulados aos mesmos contextos originais; tempos locais não são comparáveis diretamente.

## 3. Sua contribuição

1. Desenhe dois DAGs pequenos (uma cadeia e uma ramificação); marque contrações legais e explique a condição de elegibilidade.
2. Escolha em examples.csv um ganho e uma perda ou empate. Identifique os grupos e dispositivos, recalcule o ganho usando os ticks e explique o que ficou constante.
3. Compare os tamanhos da campanha completa usando by_size.csv. Uma diferença pequena não prova efeito relevante; quantifique os casos acima de 1% e abaixo de -1%.
4. Escreva 300–500 palavras respondendo à pergunta, incluindo uma limitação e uma hipótese de explicação. Não atribua automaticamente ganhos a overhead de invocação: ele não é modelado no KIOS. Pares compartilham workflows, não são observações independentes.

Entrega: desenho, tabela de dois casos, gráfico, análise própria e pasta de reprodução (ou registro de eventual impedimento).

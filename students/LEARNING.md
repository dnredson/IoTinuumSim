# Atividade 3 — IA para gerenciamento adaptativo

**Pergunta:** a IA acrescenta benefício suficiente à busca matemática para justificar seu custo?

No E2, Random Forest sugere um primeiro candidato. No E3, uma árvore ou floresta escolhe qual conjunto investigar. O certificado depende dos limites matemáticos, nunca de uma previsão. A garantia vale apenas para o conjunto escolhido.

Leia Rice (https://doi.org/10.1016/S0065-2458(08)60520-3), sobre seleção de algoritmos, e [Gate E3](../certified/GATE_E3.md). Explique por que acurácia de classificação e qualidade/custo de decisão não são a mesma métrica.

## 1. Analisar resultados existentes

```powershell
.\.venv\Scripts\python.exe -m students.ana --results study_outputs/student_inputs/IoTinuumSim_v3_e3.zip --e2 study_outputs/student_inputs/IoTinuumSim_v3_e.zip --out study_outputs/ana_analysis
```

Abra label_balance.csv, methods.csv, choices_by_graph.csv, quality.png, management.png e e2_budget.csv. O script confere que grafos de treino, validação e teste não se sobrepõem; os métodos usam cinco grafos de teste com múltiplos contextos. Regret da união é calculado usando os ótimos armazenados dos dois conjuntos; não é garantia online. O custo de seleção está incluído no tempo total.

## 2. Reprodução curta

```powershell
.\.venv\Scripts\python.exe -m certified.gate_e3 --quick --archive study_outputs/student_inputs/SyntheticWorkflows.zip --out study_outputs/ana_repro
.\.venv\Scripts\python.exe -m students.ana --results study_outputs/ana_repro --out study_outputs/ana_repro_analysis
```

A campanha rápida reduz grafos de treino e contextos, cap32 e 12 árvores. É uma verificação de funcionamento, não reprodução numérica da campanha completa com cap128/24 árvores. O treinamento é CPU. Não altere features, hiperparâmetros, splits nem escolha métodos com base no teste. Nenhuma obrigação de melhorar a IA.

## 3. Sua contribuição

1. Compare a distribuição dos rótulos em treino e validação. Por que uma validação com pouca diversidade pode não distinguir bem modelos?
2. Compare Decision Tree e Random Forest contra as duas estratégias fixas, com regret, tempo e simulações. Identifique uma decisão favorável e uma desfavorável usando per_context.csv.
3. Verifique se choices_by_graph.csv mostra escolhas diferentes para contextos do mesmo grafo. Diferencie associação observada de explicação causal.
4. No E2, compare regret e taxa de certificação após uma e cinco avaliações. Por que uma boa solução pode ainda não ter certificado de 5%?
5. Escreva 300–500 palavras interpretando os resultados, inclusive negativos. Sugira um atributo disponível antes da otimização ou uma estratégia futura de coleta de dados, sem alterar o protocolo congelado.

Entrega: dois gráficos, tabela, texto próprio e reprodução (ou registro de impedimento). Cinco grafos de teste e corpus previamente explorado não sustentam uma conclusão geral sobre inferioridade da IA.

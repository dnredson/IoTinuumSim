# Atividades de iniciação científica — WGRS

**Pergunta central:** Em que condições a otimização conjunta do agrupamento de funções e da alocação de serviços no continuum IoT oferece ganhos de latência que justificam o custo computacional da decisão?

Três atividades independentes, 2–4 horas iniciais de dedicação sugerida, com prazo combinado na reunião. O objetivo é compreender, reproduzir e interpretar evidências, não implementar outro algoritmo nem obter um resultado positivo a qualquer custo. Não são necessárias GPU, máquinas remotas ou Docker.

## Preparação (Windows PowerShell)

Na pasta de trabalho:
```powershell
git clone https://github.com/dnredson/IoTinuumSim.git
cd IoTinuumSim
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-study.txt
git rev-parse HEAD
```

Linux/macOS: use python3 para criar a venv e .venv/bin/python nos comandos seguintes. Python 3.12 é a versão de referência. Se já tiver o clone, use git pull em vez de clonar de novo. Execute sempre na raiz do repositório. Não use python -O (as verificações usam assert).

## Arquivos de entrada

A coordenação entregará privadamente os ZIPs originais, sem extrair, numa pasta local study_outputs/student_inputs:
- IoTinuumSim_v3_e.zip (E1 e E2) — necessário para agrupamento/alocação; complementar para IA.
- IoTinuumSim_v3_e3.zip (E3) — necessário para IA.
- SyntheticWorkflows.zip (dataset KIOS original, DOI 10.5281/zenodo.10978009) — necessário somente para reprodução. Pode ser obtido na página original https://zenodo.org/records/10978009; mantenha o ZIP original. O importador verifica SHA-256. Não confundir com os ZIPs de resultados.

Não há dados brutos no GitHub. Os scripts também aceitam diretórios extraídos. Todos os destinos devem ser vazios; use um nome novo ao repetir. Não publicar dados, resultados, anotações ou nomes de autores no repositório público. Enviar resultados e textos à coordenação privadamente.

## Escolha sua atividade

- [Agrupamento de funções](GROUPING.md) — script students.gabriel.
- [Alocação e custo da decisão](PLACEMENT.md) — script students.nicolas.
- [IA e seleção de estratégia](LEARNING.md) — script students.ana.

O primeiro comando de análise usa a campanha completa existente. A reprodução é um recorte, não uma nova avaliação confirmatória. Os tempos podem variar entre computadores; não substituir os valores oficiais pelos tempos locais. Cada aluno deve interpretar os dados e redigir a própria análise. O roteiro não fornece uma conclusão pronta. Referências: [escopo](../certified/WGRS_SCOPE.md), [protocolo E](../certified/GATE_E.md), [protocolo E3](../certified/GATE_E3.md) e [literatura](../certified/WGRS_RELATED_WORK.md).

Entrega: comandos, commit, provenance.json, CSVs/gráficos, relatório de 300–500 palavras com hipótese, método, evidências numéricas, interpretação e limitações. Identifique contribuições e fontes. A autoria depende da contribuição intelectual efetiva, revisão e aprovação do texto final. Nenhuma conclusão favorável à hipótese é exigida.

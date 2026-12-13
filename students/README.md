# Atividades de iniciação científica — WGRS

**Pergunta central:** Em que condições a otimização conjunta do agrupamento de funções e da alocação de serviços no continuum IoT oferece ganhos de latência que justificam o custo computacional da decisão?

Três experimentos documentados, com prazo combinado na reunião. Comece pelo [guia de conceitos](CONCEPTS.md). O foco é aprender: a campanha científica já foi executada pela coordenação. Reexecutar simulações é um aprofundamento opcional, não pré-requisito da entrega. Não são necessárias GPU, máquinas remotas ou Docker.

## Se recebeu o pacote individual

Extraia o ZIP inteiro e abra COMECE_AQUI.txt. Código, dados e resultados pré-gerados estão incluídos. Você pode estudar sem Python. Para executar, use um novo nome de --out (acrescente _local); os destinos originais contêm os resultados da coordenação. A reprodução opcional de simulações requer clone Git no commit do pacote. Se recebeu apenas o link GitHub, siga a preparação abaixo.

Coordenação: [homologação e geração de pacotes](RELEASE.md).

## Preparação (Windows PowerShell)

Na pasta de trabalho (se ainda não recebeu o pacote com código):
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
- SyntheticWorkflows.zip (dataset KIOS original, DOI 10.5281/zenodo.10978009) — necessário para gerar DAGs reais e para reprodução opcional. Pode ser obtido na página original https://zenodo.org/records/10978009; mantenha o ZIP original. O importador verifica SHA-256. Não confundir com os ZIPs de resultados.

Não há dados brutos no GitHub. Os scripts também aceitam diretórios extraídos. Todos os destinos devem ser vazios; use um nome novo ao repetir. Não publicar dados, resultados, anotações ou nomes de autores no repositório público. Enviar resultados e textos à coordenação privadamente.

## Escolha seu experimento

- [Agrupamento de funções](GROUPING.md) — script students.gabriel.
- [Alocação e custo da decisão](PLACEMENT.md) — script students.nicolas.
- [IA e seleção de estratégia](LEARNING.md) — script students.ana.

O primeiro comando de análise usa a campanha completa existente. A reprodução é um recorte, não uma nova avaliação confirmatória. Os tempos podem variar entre computadores; não substituir os valores oficiais pelos tempos locais. Cada aluno deve interpretar os dados e redigir a própria análise. Os roteiros apresentam a motivação, a metodologia, os procedimentos, as métricas e a leitura das figuras. A discussão científica fica aberta à interpretação de cada participante. Referências: [escopo](../certified/WGRS_SCOPE.md), [protocolo E](../certified/GATE_E.md), [protocolo E3](../certified/GATE_E3.md) e [literatura](../certified/WGRS_RELATED_WORK.md).

Entrega: uma breve discussão dos resultados em texto corrido, com uma ou mais figuras escolhidas pelo participante. Um ou dois parágrafos são suficientes, sem tamanho obrigatório. Não há questionário, gabarito ou conclusão esperada. Informe se utilizou os resultados pré-gerados ou executou os comandos. Não é necessário abrir CSVs, recalcular métricas, programar ou repetir simulações. As fórmulas, tabelas detalhadas e reproduções permanecem como aprofundamento opcional. Pode usar IA como tutora e apoio de redação, conforme regras institucionais, com conferência dos dados e declaração de uso. Identifique contribuições e fontes. A autoria depende da contribuição intelectual efetiva, revisão e aprovação do texto final. Nenhuma conclusão favorável à hipótese é exigida.

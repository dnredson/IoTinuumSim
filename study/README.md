# Comece aqui — piloto WGRS v2

Objetivo: aprender a investigar o gerenciamento de serviços com um modelo experimental mais rigoroso, sem precisar escrever o simulador. Cada atividade é independente. Esta versão é um piloto exploratório; a campanha científica confirmatória será congelada pela coordenação após revisão da literatura, dos parâmetros e do modelo.

## 1. Instale e valide

Python 3.11 ou 3.12 e Git. No terminal, a partir da pasta em que deseja manter o projeto:

```bash
git clone https://github.com/dnredson/IoTinuumSim.git
cd IoTinuumSim
```

Se já clonou, use `git pull` na raiz. Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-study.txt
.\.venv\Scripts\python.exe -m study.validate
```

Se tiver Python 3.11, substitua -3.12 por -3.11. Nos comandos dos demais tutoriais, substitua `python` por `.\.venv\Scripts\python.exe`. Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-study.txt
python -m study.validate
```

Execute sempre da raiz. Se houver erro, guarde a mensagem e comunique a coordenação. Não altere parâmetros ou código para forçar a aprovação.

## 2. Entenda o modelo

DAG é um grafo direcionado sem ciclos. Uma função só inicia após receber os dados de todas as predecessoras. Há cadeias lineares, ramificações e fork-join (partes paralelas voltam a se juntar). O agrupamento une funções em uma unidade gerenciável; a alocação escolhe um estágio Mist, Fog ou Cloud para essa unidade.

Na simulação de eventos discretos, o relógio avança pelos eventos de chegada, início e conclusão. Os núcleos e enlaces têm filas FIFO. Cada serviço usa um núcleo por invocação; o enlace serializa os dados, depois há propagação. Se funções estão no mesmo nó, não há transferência de rede entre elas. Um serviço agrupado soma trabalho e memória; só unimos trechos não ramificados para preservar dependências. A requisição começa no Mist e termina quando os resultados retornam ao Mist. Leia o [protocolo](PROTOCOL.md) para conhecer as unidades, parâmetros e limites.

Tempo de computação (ms) = 1000 × trabalho / velocidade + overhead. Tempo de serialização (ms) = 8000 × dados em MB / banda em Mbps, multiplicado pelo fator de rede. A propagação também é multiplicada por esse fator. O tempo da aplicação é **simulado**, independente da velocidade do seu notebook; o tempo real para uma decisão de IA é outra métrica e só deve ser comparado no mesmo host.

Cada cenário usa seis requisições, com intervalos de 20 ou 200 ms. As capacidades são ilustrativas; não se trata de infraestrutura real nem de regime estacionário. P95 de seis requisições é uma descrição do lote, não estimativa confiável de cauda populacional. O protocolo atual não modela consumo de energia, migração, falhas, reservas agregadas de memória ou deadline; não conclua sobre isso.

## 3. Escolha seu roteiro

- [E01 — Agrupamento](../experiments/E01_fusion/README.md)
- [E02 — Alocação](../experiments/E02_placement/README.md)
- [E03 — IA](../experiments/E03_learning/README.md)

Escreva sua hipótese antes de abrir os resultados. Os scripts geram CSVs e figuras; o que esperamos de você é compreender os fatores, examinar casos concretos e interpretar resultados, inclusive negativos.

## 4. Entregue

Guarde as pastas em `study_outputs/` (ignorada pelo Git) e entregue privadamente, junto aos comandos, ao resultado de `git rev-parse HEAD`, `python --version` e `python -m pip freeze`. Não altere a configuração depois de olhar o teste para tentar melhorar um resultado. Não faça upload de dados pessoais ou resultados não publicados. A coordenação fará a redação e a integração. Se usar IA, registre o auxílio e explique o raciocínio com suas próprias palavras. Não há atividade obrigatória durante o recesso.

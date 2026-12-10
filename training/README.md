# Laboratório inicial v1 — exercício analítico opcional

**Atualização:** a atividade principal agora é o [piloto experimental v2](../study/README.md). Este roteiro permanece disponível para revisão dos conceitos e comparação histórica; os resultados v1 não serão usados como evidência confirmatória.

Este material é **de treinamento**, não é a campanha científica do artigo. O objetivo é aprender a executar e explicar um experimento sem depender dos outros bolsistas. O trabalho coletivo tem como destino pretendido o WGRS 2027 (Workshop de Gerência e Operação de Redes e Serviços, SBRC), condicionado à chamada oficial. Investigaremos trade-offs de gerenciamento de serviços e quando IA pode ou não agregar valor.

## 1. Preparação (uma única vez)

Instale Git e Python 3.11 ou 3.12. Abra o terminal (PowerShell no Windows; terminal no Linux/macOS).

```bash
git clone https://github.com/dnredson/IoTinuumSim.git
cd IoTinuumSim
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-training.txt
.\.venv\Scripts\python.exe -m training.smoke_test
```

Se tiver Python 3.11, substitua `-3.12` por `-3.11`. Nos próximos comandos dos tutoriais, substitua `python` por `.\.venv\Scripts\python.exe`. Não é necessário alterar a política de execução do PowerShell.

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-training.txt
python -m training.smoke_test
```

Execute sempre a partir da raiz do repositório. Se faltar permissão para clonar, solicite acesso à coordenação. Se um comando falhar, copie a mensagem completa do erro; não altere aleatoriamente o código para fazê-lo funcionar.

## 2. O que está sendo modelado?

Uma aplicação IoT pode ser representada por um grafo acíclico direcionado (DAG). Cada vértice é uma função; cada aresta é uma dependência e pode carregar dados. Exemplo: coleta → filtragem → agregação → decisão → atuação.

Neste primeiro exercício o grafo é uma **cadeia**, caso particular de DAG. O código não executa microsserviços reais: calcula o tempo de uma requisição por um modelo analítico simplificado. Mist, Fog e Cloud possuem velocidades fictícias de 100, 400 e 1600 unidades de trabalho/s, respectivamente. A memória limita cada serviço individualmente (128, 512, 4096 MB); não há fila, contenção, paralelismo, migração ou consumo energético. Cada serviço adiciona 2 ms de overhead fictício, mesmo quando está no mesmo nó. Os valores não foram calibrados em hardware.

Para um serviço com trabalho W e velocidade C: tempo de computação = 1000 × W/C ms. Para cada enlace atravessado: tempo = fator de rede × (propagação em ms + 8000 × tamanho em MB / banda em Mbps). Os enlaces Mist–Fog e Fog–Cloud têm, respectivamente, 5 e 40 ms e 10 e 50 Mbps. A requisição parte do Mist e o resultado retorna ao Mist. O volume de tráfego é expresso em MB-enlace (um mesmo MB atravessando dois enlaces conta duas vezes). A latência é a soma dos custos da cadeia.

O tempo calculado não depende da velocidade do seu notebook. O tempo que seu computador leva para rodar Python **não** é a métrica do experimento. Estes dados artificiais não demonstram desempenho em infraestrutura real.

## 3. Escolha seu roteiro

- [E01 — Agrupamento de funções](../experiments/E01_fusion/README.md)
- [E02 — Alocação de serviços](../experiments/E02_placement/README.md)
- [E03 — Seleção com IA](../experiments/E03_learning/README.md)

Cada roteiro é independente, usa o mesmo modelo e tem previsão de 2–5 horas de treinamento. O trabalho científico posterior será orientado separadamente. O cronograma provisório prevê treinamento em dezembro, simulador científico em janeiro, experimentos em fevereiro e redação em março, sem assumir uma data oficial de submissão. A entrega deste exercício será combinada na reunião de acompanhamento, sem trabalho obrigatório no recesso.

## 4. Entrega e reprodutibilidade

Antes de executar, anote sua hipótese. Depois, guarde os arquivos da execução base e da modificada em pastas distintas. Não apague resultados desfavoráveis. Registre:

```bash
git rev-parse HEAD
python --version
python -m pip freeze
```

Entregue por canal privado os dois diretórios de resultados, os comandos executados, as versões acima e uma explicação curta com suas próprias palavras (5–10 linhas por pergunta). Não publique nomes, identificadores, dados pessoais ou material que comprometa a revisão anônima. A pasta `training_outputs/` está ignorada pelo Git; compacte os resultados se necessário. Não edite o manuscrito nem os arquivos das outras frentes.

Se utilizar IA para auxílio, registre o que foi utilizado e valide as explicações. A reunião de acompanhamento será usada para discutir o raciocínio, não somente conferir a execução.

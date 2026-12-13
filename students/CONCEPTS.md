# Antes de começar: conceitos dos experimentos

Não é necessário memorizar fórmulas. Use este material como consulta para interpretar as figuras. Os exemplos numéricos são explicativos; os cálculos manuais são opcionais.

## 1. A aplicação
Imagine um sensor que coleta uma imagem, filtra o ruído, detecta um objeto e gera um alerta. Cada etapa é uma função. Um workflow é o conjunto dessas funções com suas dependências. Um DAG (grafo direcionado acíclico) tem setas que indicam dependências, sem caminhos que retornem ao ponto inicial.

Exemplo: A → B → C. B depende de A, C depende de B. Em A → B e A → C, B e C podem executar em paralelo quando A terminar, se houver recursos.

## 2. A infraestrutura
Mist é a computação junto ao sensor; Fog/Edge é a computação próxima ou intermediária; Cloud é o datacenter. No KIOS usamos quatro dispositivos Edge, um Hub e uma Cloud. Um dispositivo rápido pode ser uma escolha ruim quando a comunicação ou a fila é cara. CPU, memória e capacidades especiais limitam as escolhas.

## 3. Duas decisões
Agrupamento: transformar uma cadeia de funções em um serviço (não é compilação real neste simulador). Alocação: escolher em qual dispositivo cada serviço executa. Um plano contém as duas decisões. No nosso modelo, uma contração exige que A tenha somente B como sucessor, B tenha somente A como predecessor e exista dispositivo elegível para o grupo. O agrupamento de uma cadeia pode alterar o escalonamento mesmo quando nenhuma comunicação de rede é economizada.

## 4. Medindo a qualidade
Latência L: tempo médio de resposta simulado das requisições. Os arquivos guardam a soma em ticks de microssegundos. Se 6 requisições somam 600.000 ticks, L=600.000/(6×1000)=100 ms.
Tempo de gerenciamento T: tempo medido no computador para gerar e avaliar candidatos, incluindo seleção quando aplicável. Não é a mesma medida que L.
Ganho de latência: 100×(L_antiga-L_nova)/L_antiga. Se passamos de 100 para 80 ms, ganho=20%; se passamos de 100 para 120, ganho=-20%.
Speedup: tempo de referência dividido pelo tempo da proposta. 100/50=2×.
Regret: perda relativa frente ao melhor candidato conhecido. Se o ótimo do conjunto vale 100 ms e escolhemos 105 ms, regret=5%. O ótimo de referência exige avaliação offline; não é conhecido automaticamente na operação.

## 5. Busca certificada
Imagine que já simulamos um candidato que vale 100 ms. Outro tem limite inferior 120 ms: não precisa simulá-lo para concluir que não melhora a escolha. O limite inferior nunca pode exceder a latência daquele candidato no modelo. Se a menor garantia entre os candidatos restantes vale 95 ms, o ótimo do conjunto está entre 95 e 100 ms. Gap certificado=100×(100/95-1)=5,26%. Mesmo se o ótimo real do conjunto for 100 ms (regret zero), ainda não conseguimos certificar 5%. O certificado é conservador. Ele não vale para todas as configurações imagináveis ou uma infraestrutura física.

## 6. Aprendizado de máquina
Treino: exemplos usados para ajustar o modelo. Validação: exemplos separados para escolher configurações do modelo. Teste: exemplos reservados para avaliar a escolha congelada. Um rótulo é a resposta conhecida para um exemplo de treino. Uma feature é uma informação disponível antes da decisão, por exemplo número de funções.
Uma árvore de decisão faz perguntas sobre features; uma floresta combina várias árvores. Nosso E2 prevê latências e sugere um candidato. E3 escolhe qual conjunto investigar. Nenhuma previsão pode substituir uma garantia matemática.

## 7. Como escrever ciência
Observação: o que a tabela realmente mostra. Hipótese: uma possível explicação. Limitação: o que não conseguimos concluir. Exemplo: "Neste contexto, o plano B teve 20% menor latência. Uma hipótese é a redução de comunicação. Como os planos também diferem em alocação, não podemos atribuir toda a diferença ao agrupamento." Não invente dados, não transforme associação em causalidade, nem generalize resultados simulados para todo o mundo real.

Use IA como tutora, para entender código e melhorar a redação, se permitido pelas regras da instituição. Confira todos os números nos arquivos, cite as fontes, registre o auxílio recebido e esteja preparado para explicar suas conclusões com suas palavras. Autoria exige contribuição efetiva, não apenas texto gerado.

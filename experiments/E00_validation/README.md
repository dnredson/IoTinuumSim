# E00 — Validação do piloto e preparação da campanha confirmatória

Execute `python -m study.validate`. O teste inclui computação em um nó, cadeia, fork-join, fila de CPU, FIFO de enlace, tráfego, inviabilidade e repetição determinística. Compare os CSVs em execuções repetidas, preservando versões e sementes. Isso verifica o modelo implementado contra casos analíticos, não demonstra validade externa.

Leia [o protocolo v2](../../study/PROTOCOL.md). Antes de utilizar os resultados em uma submissão: revisão independente das semânticas, justificativa quantitativa dos parâmetros, sensibilidade, revisão bibliográfica, congelamento da versão e novos grupos para confirmação. Não publique saídas do validador privado nem resultados preliminares identificáveis.

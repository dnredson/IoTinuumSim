# Homologação dos tutoriais — coordenação

Não distribuir antes da homologação e revisão visual. Esta etapa não roda novas simulações.

## 1. No clone atual (PowerShell)

```powershell
git pull
.\.venv\Scripts\python.exe -m pip install -r requirements-study.txt
.\.venv\Scripts\python.exe -m students.prepare --check-only
.\.venv\Scripts\python.exe -m students.prepare
```

O script procura os ZIPs em study_outputs/student_inputs, Downloads e, para KIOS, study_outputs/external_sources/kios. Copia somente originais com SHA-256 confirmado. Se necessário indique caminhos explícitos:
```powershell
.\.venv\Scripts\python.exe -m students.prepare --kios "C:\caminho\SyntheticWorkflows.zip" --e1 "C:\caminho\IoTinuumSim_v3_e.zip" --e3 "C:\caminho\IoTinuumSim_v3_e3.zip"
```
Cada execução usa um diretório novo study_outputs/student_release_*. Opcional --out para destino vazio. Não execute com python -O. Se faltar um ZIP, recupere o original enviado à coordenação: recomprimir pode alterar o hash.

## 2. Resultado esperado

Se os seis comandos obrigatórios passarem, serão gravados logs, figuras_e1, gabriel_analysis, nicolas_analysis, ana_figuras, ana_dag, ana_analysis, três ZIPs privados WGRS_Gabriel.zip / WGRS_Nicolas.zip / WGRS_Ana.zip e acceptance.json com PASS_AUTOMATED. O manifesto registra commit, versões de dependências diretas, hashes de entradas e pacotes.

Checagens: 9.304 pares (2.347 ganhos, 6.061 empates, 896 perdas), 100 contextos E1 (81 ganhos, 76 preferem conjunta sob J=L+T), 200 linhas contexto×método E3 (40×5). Árvore reconstruída idealmente coincide em 40/40; divergência por versão de biblioteca é avisada, não escondida.

## 3. Revisão manual obrigatória

- Abra todos os PNGs e confira rótulos, setas, cores e legenda. Abra agrupamento_exemplos.csv e alocacao_exemplos.csv: devem conter exemplos positivos e negativos.
- Extraia os três pacotes em pastas separadas e abra COMECE_AQUI.txt, students/CONCEPTS.md e o tutorial correspondente.
- Teste instalação em ambiente limpo com requirements-validated.txt e os comandos obrigatórios, usando nomes novos para --out. Para testar clone limpo, clone o repositório no commit do manifesto, copie os três ZIPs e repita students.prepare. Não é necessário repetir simulações. Os pacotes incluem código e versões diretas, não Python nem wheels; outras plataformas podem variar.
- Confira se a motivação, metodologia, métricas e figuras são compreensíveis sem cálculos ou leitura obrigatória de CSV. A entrega é uma discussão aberta em texto corrido acompanhada de figuras escolhidas, sem questionário, gabarito ou tamanho obrigatório.
- Só depois envie os ZIPs privadamente. Os relatórios originais podem conter metadados do host; o E1 original inclui E2. Revise antes de compartilhar. Se houver problema com Python, usar os materiais pré-gerados é suficiente para a atividade principal.

## 4. Falhas comuns

Arquivo ausente: --check-only ou caminhos explícitos. Destino não vazio: escolha outro --out. ModuleNotFoundError: instale dependências dentro da venv. Hash divergente: recupere o original. Se não houver PASS_AUTOMATED, não distribua; leia logs/. Não apague resultados oficiais.

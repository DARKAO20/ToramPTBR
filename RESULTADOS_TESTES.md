# Resultados de verificação — ToramPTBR

Verificações executadas no pacote desta versão:

- `python -m compileall -q .` — passou.
- Testes focados de OCR de habilidades, banco offline Coryn, classificação de telas, filtro inteligente e estabilidade/posicionamento de diálogos: **39 passaram**.
- Suíte geral, excluindo `tests/test_exibicao.py`: **157 passaram, 5 falharam, 1 ignorado**.

Falhas ainda conhecidas na suíte geral:

1. `tests/test_fluxo_interface.py`: o teste automatizado não encontrou as etiquetas de tradução no tempo esperado.
2. `tests/test_integracao.py`: em imagens sintéticas, o Tesseract perdeu palavras no começo de algumas linhas (por exemplo, “Defeat” e “Talk to”) e uma segunda linha.

Essas falhas são relacionadas à leitura/temporização da interface e não foram mascaradas. A verificação com imagens sintéticas não substitui um teste dentro do Toram Online real.

A sincronização online do Coryn Club depende de conexão à internet e não foi validada neste ambiente. O banco local, importação simulada e reutilização offline foram cobertos pelos testes focados.


## Verificação adicional da versão v5

- `python -m compileall -q .` — passou após as alterações.
- Testes focados de pacote comunitário, banco Coryn offline, OCR de habilidades, filtro inteligente e estabilidade/posicionamento de diálogos: **35 passaram**.
- A suíte geral foi iniciada, mas excedeu o limite de execução deste ambiente; não há resultado novo da suíte completa.
- A interface gráfica precisa ser validada no Windows com PySide6 e o Toram Online aberto.

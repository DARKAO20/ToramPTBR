# ToramPTBR v25 — diálogos, missões e posicionamento

- Diálogos e missões: tradução abaixo do bloco original.
- Renderização: preserva quebras de linha explícitas do OCR.
- Missões: tenta a leitura complementar das regiões de Goal e Description
  mesmo quando a primeira leitura reconhece apenas o rótulo Quest/título.
- Inventário/equipamentos: deixam de ser forçados para baixo; o posicionador
  tenta primeiro o espaço lateral e mantém a proteção contra colisões.
- OPUS-MT, direção inglês → português brasileiro, cache e glossário da v24
  foram mantidos.

Validação: sintaxe Python e integridade do ZIP verificadas. O tempo de
inicialização não foi alterado sem medição; é necessário medir separadamente
o carregamento da interface, Tesseract e modelo local. Teste real dentro do
Toram ainda é necessário para confirmar recuperação das regiões da missão
e posicionamento lateral em diferentes telas.

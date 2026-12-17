# ToramPTBR v18 — prioridade de tradução e leitura de habilidades

## Melhorias

- A fila de tradução agora prioriza diálogos e missões, depois habilidades, equipamentos/itens, inventário, menus/monstros, chat e textos gerais. A ordem visual é preservada dentro de cada prioridade.
- Para telas explicitamente classificadas como habilidades, quando a primeira leitura OCR traz pouco conteúdo, é feita uma leitura complementar em bloco (Tesseract PSM 6). A alternativa só é combinada quando acrescenta texto; não substitui uma leitura principal mais completa.
- Glossário ampliado com termos de habilidades, custos, efeitos, duração, alcance e atributos recorrentes.
- Mantido o formato aprovado: inglês acima e tradução completa abaixo.

## Verificação automatizada

- `python -m compileall -q .`: concluído sem erros.
- `pytest -q --ignore=tests/test_integracao.py`: 208 passaram, 1 ignorado.
- `pytest -q tests/test_integracao.py`: 6 passaram e 2 falharam porque o Tesseract deste ambiente reconheceu “Talk” como “0” em uma imagem sintética. O OCR não foi alterado com uma substituição automática especulativa, para evitar inventar palavras em outras telas.
- Não foi possível validar a execução dentro do Toram Online no Windows; teste real continua necessário.

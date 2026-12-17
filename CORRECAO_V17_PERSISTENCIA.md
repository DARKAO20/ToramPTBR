# ToramPTBR v17 — correção de persistência e remoção

## Alterações

- Rótulos curtos classificados como diálogo não recebem mais a mesma tolerância de desaparecimento de diálogos longos. Isso evita que uma linha antiga permaneça visível por dois ciclos depois de ser removida ou substituída.
- Diálogos longos (40 caracteres ou mais) mantêm a tolerância de um quadro para absorver oscilações de animação e leituras parciais.
- Quando o OCR não retorna blocos, uma leitura curta ainda pode sobreviver a uma falha isolada, desde que a assinatura visual continue presente; se os pixels desaparecerem, ela é removida no ciclo seguinte.
- O limite usado na publicação do overlay foi alinhado à regra de persistência para evitar diferenças entre o estado interno e o que aparece na tela.

## Verificação

- `tests/test_exibicao.py`, `tests/test_dialogo_estabilidade.py` e `tests/test_ocr_adaptativo_v16.py`: 18 passaram.
- Suíte sem `tests/test_integracao.py`: 205 passaram, 1 ignorado.
- `tests/test_integracao.py`: 6 passaram e 2 falharam porque o Tesseract instalado neste ambiente reconheceu "Talk" como "0" nos dois cenários. Isso é uma falha de reconhecimento OCR dependente do mecanismo/ambiente, não uma falha dos testes de remoção/persistência.
- Não foi possível validar dentro do cliente Toram Online/Windows nesta execução.

## Layout

Mantido o comportamento aprovado: texto original em inglês acima e tradução completa em português abaixo.

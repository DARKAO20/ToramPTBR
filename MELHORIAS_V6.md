# ToramPTBR v6 — OCR de habilidades e estabilidade visual

Esta versão parte do pacote v5 e preserva os recursos já existentes, incluindo o banco offline Coryn e a importação/exportação de pacotes de correções.

## Alterações

1. **OCR de habilidades:** a terceira variante de imagem (nitidez reforçada) agora também é usada na leitura complementar. Ela roda com PSM 6, enquanto as variantes de contraste e binária continuam usando PSM 6 e 12. Isso tenta recuperar descrições pequenas sem adicionar duas leituras extras à rotina.
2. **Menos desaparecimento de legendas:** rótulos curtos e textos longos agora recebem a mesma tolerância de duas falhas consecutivas do OCR antes de serem removidos, desde que não haja outro texto reconhecido ocupando a região.
3. **Testes de regressão:** adicionados testes para garantir que a variante nitidificada existe e que um rótulo curto traduzido sobrevive a uma falha isolada do OCR.

## Limitações

- Não foi possível testar com o Toram Online aberto no Windows nesta execução.
- O OCR depende da qualidade da captura, escala, idioma do Tesseract e contraste do jogo.
- O teste completo da suíte foi iniciado, mas excedeu o limite de execução do ambiente. Os testes focados listados abaixo terminaram normalmente.

## Verificações desta versão

- `python -m compileall -q .`: concluído sem erros.
- `pytest -q tests/test_ocr_habilidades.py tests/test_dialogo_estabilidade.py tests/test_ocr_filtro_inteligente.py tests/test_pacote_correcoes.py tests/test_coryn_offline.py`: **35 passaram**.
- Integridade do ZIP: verificada com `unzip -t`.

# OCR da tela de habilidades

## O que mudou
- `Skill` ou `Skills` isolado agora ativa o perfil de leitura de habilidades, sem classificar textos ambíguos como `Item Quest Skill`.
- O OCR faz leituras complementares com PSM 6 e PSM 4.
- Também testa versões em escala ampliada com autocontraste, nitidez e limiar adaptativo, usando PSM 6 e PSM 12.
- As leituras são unidas por posição e similaridade para não duplicar o nome da habilidade quando uma segunda leitura recupera a descrição.
- As tentativas adicionais são OCR local; só os textos reconhecidos seguem para o tradutor.

## Como testar sem gastar limite
1. Execute `pytest -q tests/test_ocr_habilidades.py tests/test_classificacao_telas.py tests/test_correcao3_layout.py`.
2. Isso testa a ativação da categoria, a união de nome + descrição, a remoção de duplicatas e as imagens de contraste.
3. Quando o limite do provedor voltar, abra a tela de habilidades no Toram e confira se nome e descrição aparecem traduzidos.

## Limitação
O teste automático usa imagens sintéticas e dados OCR simulados; ele valida a lógica de processamento, mas não garante a leitura perfeita de todas as fontes, resoluções ou temas da tela real do Toram. A verificação final no jogo continua necessária.

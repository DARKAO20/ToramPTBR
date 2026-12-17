# ToramPTBR v9 — Correção da tela de missões

Esta atualização acrescenta leitura OCR especializada para a janela de detalhes de missões do Toram Online.

## O que mudou
- A classificação da tela usa os tokens brutos do OCR antes da rotina de diálogo, evitando que a caixa escura da missão seja confundida com uma fala da história.
- A leitura é dividida em regiões independentes: título, objetivo, descrição, botões inferiores e botão de detalhes.
- As coordenadas de cada região são restauradas para a captura original.
- Linhas do objetivo e da descrição não são misturadas numa única frase.
- Foram acrescentadas traduções offline para os rótulos da interface e para as frases da captura de teste.
- A captura enviada foi incluída como teste de regressão em `tests/fixtures/quest_details_sample.webp`.

## Teste reproduzível
Com Tesseract instalado e dependências do projeto disponíveis:

```bash
pytest -q tests/test_ocr_missoes.py
```

O teste verifica a categoria `missões` e a leitura de `Find Tenert`, das três linhas da descrição e dos rótulos visíveis.

## Limitação conhecida
O OCR da captura de referência não reconheceu com segurança todos os botões inferiores (`Check Goals` e `Description`). Os textos principais do título, objetivo e descrição foram reconhecidos. O resultado pode variar conforme resolução, escala e nitidez da captura.

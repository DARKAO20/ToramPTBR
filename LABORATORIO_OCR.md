# Laboratório de OCR — v8

Na aba **Diagnóstico**, use **Testar uma captura…** para selecionar uma imagem PNG/JPG/BMP do Toram.
O teste executa o OCR localmente e lista os blocos com uma classificação conservadora:

- **confiável**: confiança estimada alta;
- **revisar**: resultado intermediário, deve ser conferido;
- **não reconhecido**: fragmento suspeito, descartado antes de enviar ao tradutor.

As imagens selecionadas não são enviadas para a internet.

## Tradução offline opcional

Instale `requirements-offline.txt` e depois instale o pacote de idioma `en -> pt` no Argos Translate. Se o pacote não estiver instalado, o provedor informa isso sem interromper o aplicativo. A opção Automático inclui Argos no início da cadeia somente quando a biblioteca estiver instalada.

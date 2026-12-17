# ToramPTBR v15 — estabilidade, economia de cotas e privacidade

## Novidades
- Cache de tradução compartilhado entre provedores: uma frase traduzida por um serviço é reutilizada ao trocar para outro, respeitando idioma, categoria e assinatura do glossário.
- Opção de privacidade para impedir que mensagens da categoria chat sejam enviadas a serviços externos. Quando ativada, correções e dados locais continuam sendo consultados; se não houver tradução local, o texto original é mantido.
- A opção de privacidade do chat é configurável na aba Tradução e fica desativada por padrão para preservar o comportamento anterior. Ative-a se não quiser enviar mensagens do chat para provedores online.
- Mantidos o layout original acima/tradução abaixo, a persistência de diálogos, OCR, glossário, banco Coryn e provedores da v14.

## Testes desta atualização
- 32 testes direcionados passaram: cache compartilhado, privacidade, provedores automáticos, provedores adicionais, estabilidade de diálogos, layout de diálogos e separação de regiões.
- `compileall` passou.
- A suíte completa foi iniciada, mas excedeu o limite de execução; não é declarada como aprovada.

## Observação
O cache novo é independente do nome do provedor, mas mantém separação por idioma, categoria e glossário para evitar reutilizar traduções em contextos diferentes.

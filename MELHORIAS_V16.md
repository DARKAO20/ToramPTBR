# ToramPTBR v16 — OCR adaptativo e pacote de melhorias

## O que já estava disponível e foi preservado da v15
- Regiões personalizadas para leitura e áreas ignoradas, com categorias por região.
- Classificação conservadora de telas quando a região está em modo geral.
- Tratamento especial de habilidades e missões, leitura de diálogos longos e retenção contra leituras parciais.
- Opção de diagnóstico OCR local, laboratório para testar uma captura, correções manuais, importação/exportação de correções e banco offline Coryn.
- Cache compartilhado entre provedores e opção para não enviar o chat a tradutores externos.
- Layout de exibição aprovado: texto original acima e tradução completa abaixo.

## Novidade da v16
- Segunda passagem OCR adaptativa para inventário, equipamentos, itens, menus e monstros.
- A segunda passagem só é executada quando a leitura inicial está vazia, curta ou com confiança média baixa; isso evita aumentar o processamento em todas as capturas.
- Usa contraste, nitidez e uma variante de alto contraste, com segmentações Tesseract diferentes.
- Combina as leituras pela posição para evitar duplicar palavras e só troca um bloco por uma leitura mais informativa quando a confiança é compatível.
- As imagens processadas são temporárias em memória; não são enviadas a serviços externos nem gravadas em disco por esta melhoria.

## Coryn Club: limite da integração
A integração existente importa itens, monstros e mapas da API documentada. A API integrada não fornece neste projeto um catálogo oficial de habilidades, missões ou falas; esses conteúdos continuam dependendo do OCR, glossário e correções manuais. Não se inventam dados nem traduções para preencher essa lacuna.

## Testes desta atualização
- 39 testes direcionados passaram, incluindo OCR adaptativo, habilidades, missões, estabilidade de diálogos, cache/privacidade, correções e Coryn.
- `compileall` passou.
- A suíte completa não foi aprovada: a execução encontrou uma falha no teste assíncrono `test_cada_traducao_aparece_sem_esperar_as_outras`, que também falhou quando executado isoladamente, e a execução completa excedeu o limite de tempo. O comportamento precisa de validação adicional em ambiente Windows com Toram aberto.

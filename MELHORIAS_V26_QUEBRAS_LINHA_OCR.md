# ToramPTBR v26 — correção de quebras de linha e reconhecimento de missões

## Alterações
- A renderização agora normaliza quebras de linha reais (`CRLF`, `CR` e `LF`) e separa os parágrafos corretamente. Isso evita que diálogos e descrições que chegam com múltiplas linhas sejam tratados como uma única linha por causa de escapes duplicados.
- A junção de blocos OCR usa separadores de nova linha reais e normaliza espaços com regex funcional.
- A detecção complementar da tela de missão reconhece a palavra `Quest` com limite de palavra correto.
- O filtro de caminhos externos do Windows usa padrões regex funcionais para caminhos como `C:\Users\...`.
- Testes antigos que contradiziam o comportamento da v25 foram atualizados: diálogos/missões podem ser forçados para baixo; inventário/equipamentos/itens não são forçados para baixo e podem usar posicionamento lateral.

## Validação executada
- 26 testes direcionados de layout, posicionamento, quebras de linha e regras de categoria: aprovados.
- `compileall` em todo o projeto: aprovado.
- Uma execução mais ampla de testes OCR excedeu o limite de tempo desta sessão; não é declarada como aprovada.
- Não foi possível testar em uma sessão real do Toram Online no Windows. O teste final no jogo ainda é necessário.

## Escopo
Esta versão corrige problemas concretos encontrados na base v25. Não representa uma reescrita completa do OCR nem garante que todas as falhas visuais relatadas tenham sido resolvidas.

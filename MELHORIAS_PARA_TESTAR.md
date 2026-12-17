# ToramPTBR — bateria de testes da versão ampliada

## O que foi ampliado nesta versão
- Glossário para habilidades: níveis, efeitos, tipos, passivas/ativas, combos, elementos e custos.
- Glossário para equipamentos: arma, armadura, potencial, estabilidade, refinamento, resistências e bônus.
- Glossário para missões: objetivos, progresso, alvos, ações, recompensas e estados.
- Glossário para ferreiro/síntese: materiais necessários, custo, criação, aprimoramento e taxa de sucesso.
- Glossário para chat/sistema: convites, entrada/saída de grupo e guilda, mensagens e avisos comuns.
- Categorias OCR já existentes foram preservadas; configure regiões específicas para habilidades, equipamentos, missões, menus, chat e sistema para obter melhor agrupamento.
- Mantidos o filtro de falsos positivos em diálogos, a estabilidade de textos longos e o mecanismo de provedores/cache da versão-base.

## Roteiro de teste no Toram Online
1. **Diálogo da história:** avance por 5 falas, incluindo uma fala longa. Confirme que não surgem palavras do cenário e que a tradução não pisca.
2. **Habilidades:** abra a árvore, selecione uma habilidade ativa e uma passiva. Confira nome, descrição, nível, MP Cost, alcance e efeitos.
3. **Equipamentos:** abra uma arma e uma armadura com vários atributos. Confira ATK/DEF, HP/MP, crítico, resistência, estabilidade, potencial e refinamento.
4. **Missões:** abra o diário, uma missão ativa e seus objetivos/recompensas. Confira se as linhas permanecem separadas.
5. **Ferreiro/síntese:** abra criação, materiais necessários, custo e taxa de sucesso.
6. **Chat e sistema:** teste mensagem de grupo/guilda, convite, entrada/saída e avisos do sistema. Confirme que o nome do jogador não é traduzido indevidamente.
7. **Persistência:** deixe cada tela parada por 30 segundos. Confira se as traduções permanecem estáveis e não duplicam.
8. **Desempenho:** navegue rapidamente entre duas telas e observe se o OCR não mistura textos de uma tela com a outra.

## Observação
O glossário só padroniza termos que aparecem exatamente no texto reconhecido. Não é uma tradução oficial ou completa de todas as habilidades/itens do Toram. Nomes próprios, nomes de skills específicos e abreviações desconhecidas podem continuar dependendo do provedor. Não há garantia de que toda tela será reconhecida sem configurar sua região.

## Reconhecimento automático de telas

- Quando a região estiver como `geral` (inclusive captura da tela inteira), o OCR usa palavras-chave reconhecidas para identificar habilidades, inventário, equipamentos, missões, chat, menus e monstros.
- A categoria só é aplicada quando há pelo menos duas pistas consistentes; texto genérico ou ambíguo permanece como `geral`.
- A categoria detectada é enviada ao agrupador de linhas e ao glossário, sem alterar as regiões personalizadas do usuário.
- Teste no jogo: abrir inventário, equipamentos, habilidades e missões sem configurar regiões; conferir se os textos continuam separados corretamente e se o glossário correspondente é aplicado.


## Pacotes comunitários de correções (v5)

Na aba **Correções**, use **Exportar pacote…** para salvar as correções manuais em um arquivo JSON e compartilhar com outras pessoas. Em outro computador, use **Importar pacote…** para adicionar essas traduções ao banco local.

- O pacote contém somente texto original, tradução e categoria; não inclui histórico, cache, chaves de API ou dados da conta.
- A importação valida o arquivo inteiro antes de gravar, limita o pacote a 10.000 entradas e não apaga correções diferentes já existentes.
- Se uma correção tiver a mesma frase original de uma correção local, a versão importada substitui aquela entrada.
- O recurso funciona offline e não faz chamadas a serviços de tradução.

### Teste rápido
1. Na aba Correções, salve duas correções de teste.
2. Clique em **Exportar pacote…** e salve o JSON.
3. Em outro perfil/instalação, clique em **Importar pacote…**.
4. Confira se as duas correções aparecem e se uma correção local diferente foi preservada.
5. Teste um arquivo JSON inválido: o programa deve mostrar erro e não importar parcialmente.

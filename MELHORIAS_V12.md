# ToramPTBR v12 — memória contextual e backup automático

Base: v11 (layout unificado aprovado na tela de missões).

## Alterações

- Correções manuais agora podem ser específicas por categoria, permitindo que a mesma expressão tenha traduções diferentes em habilidades, itens, menus etc.
- O tradutor consulta primeiro a correção da categoria atual e depois uma correção geral.
- Se houver correções conflitantes em outras categorias, o sistema não escolhe uma tradução arbitrariamente.
- Migração automática das correções da tabela antiga para a nova estrutura contextual; a tabela antiga é mantida para compatibilidade.
- A aba Correções permite selecionar a categoria ao salvar e ao carregar uma correção.
- Ao fechar normalmente o programa, cria backup consistente do SQLite na pasta `%APPDATA%/ToramPTBR/backups` (ou pasta de dados configurada) e conserva os cinco backups mais recentes.
- Mantidos o posicionamento aprovado: original primeiro e tradução completa abaixo; regiões de OCR, cache, Coryn e pacotes comunitários existentes.

## Testes desta atualização

- `compileall`: aprovado.
- Testes focados de correções contextuais, migração, backup, Coryn, diálogos, missões, habilidades e posicionamento: 61 aprovados.
- Suíte ampla anterior desta base: 185 aprovados, 4 falhas conhecidas de OCR/temporização e 1 ignorado. As falhas são de reconhecimento de palavras iniciais em imagens sintéticas e temporização do fluxo de interface; não são contabilizadas como aprovadas nesta atualização.
- Não foi possível executar a interface real do Windows com Toram Online nesta sessão.

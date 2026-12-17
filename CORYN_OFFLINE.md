# Banco offline do Coryn Club

1. Abra o ToramPTBR conectado à internet.
2. Entre na aba **Banco Toram**.
3. Clique em **Baixar / atualizar banco** e aguarde o término.
4. Depois disso, itens, monstros e mapas baixados podem ser pesquisados sem internet.
5. Durante o jogo, o tradutor procura o nome exato no catálogo local antes de usar um serviço externo. Quando traduz um registro do Coryn pela primeira vez, grava a tradução para reutilizar offline nas próximas vezes.

**Importante:** o Coryn Club fornece principalmente dados em inglês. A API pública documenta itens, monstros e mapas; não fornece um conjunto pronto de traduções PT-BR nem todos os textos de história/habilidades/quests. Esses textos continuam usando glossário, cache e provedores configurados.

A sincronização é manual e requer conexão. Nenhuma consulta ao Coryn Club é feita durante a tradução em jogo. Dados já baixados permanecem no arquivo SQLite local em `%APPDATA%\ToramPTBR\toram.db` (Windows). API/documentação: https://coryn.club/api/

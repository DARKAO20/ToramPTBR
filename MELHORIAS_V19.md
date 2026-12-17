# ToramPTBR v19 — equipamentos, termos técnicos e rótulos

## Alterações

- Reforçada a classificação de telas de equipamentos com pistas específicas do Toram: tipo de arma, arma principal, item não negociável, ATK base, atributos, refinamento e slot.
- Adicionada leitura OCR complementar em painéis de equipamento: detalhes do item à esquerda, cabeçalho e lista de armas à direita e botão inferior. Cada recorte é lido com PSM 11 e PSM 6; os resultados são combinados por posição para reduzir perda de linhas e duplicações.
- Ampliado o glossário para termos vistos nas capturas: Two-Handed Sword, Untradable, Wind Element, Base ATK, Equipment for Guard, Unequip e seleção/troca de arma.
- Melhorados termos de habilidades: Skill Points Left e Flinch.
- Acrescentados rótulos de missões: Check Goals e View Details, além de outros rótulos da tela de equipamento.
- Mantido o padrão visual: inglês original acima e tradução em português abaixo.

## Testes

- `python -m compileall -q .`: passou.
- Testes direcionados de equipamentos, glossário, habilidades, missões e classificação: 22 passaram.
- A suíte ampla foi iniciada, mas excedeu o limite de execução deste ambiente durante um teste OCR com Tesseract; portanto, não há resultado de suíte completa nesta versão.
- A leitura das novas regiões precisa ser confirmada no Toram Online em Windows com as capturas reais do usuário.

## Observação

Nomes próprios de equipamentos, como Bone Blade, não são traduzidos automaticamente para evitar renomear itens oficiais. O tipo/categoria do item, atributos e descrições são tratados separadamente.

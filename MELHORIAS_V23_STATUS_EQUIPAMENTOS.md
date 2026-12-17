# ToramPTBR v23 — status, equipamentos e vocabulário contextual

Base: ToramPTBR v22. O provedor OPUS-MT local, a memória de correções,
a sobreposição e os recursos anteriores foram mantidos.

## Melhorias
- Glossário ampliado para STR, INT, VIT, AGI, DEX, LUK, ATK, MATK, DEF,
  MDEF, HIT, FLEE, ASPD e CSPD.
- Vocabulário de equipamentos: Sub-Weapon, Staff, Magic Device, Crysta,
  Untradable, Remove Equipment e termos correlatos.
- Vocabulário de inventário e habilidades; Xmas/Christmas padronizados como Natal.
- Nomes próprios como Santa Potum, Kanade's Cube e Spina preservados.
- Classificação de telas ampliada para status, habilidades e seleção de subarma.

## Limite conhecido
Esta versão melhora terminologia e classificação, mas não implementa ainda
fusão geométrica genérica de linhas OCR. Agrupar indiscriminadamente linhas
pode juntar rótulos independentes, atributos e descrições diferentes. A etapa
seguinte deve ser validada com capturas reais de cada painel antes de alterar
o comportamento de agrupamento do OCR.

## Testes
Foi adicionada uma suíte para os termos e categorias dos casos dos prints.
O teste com o jogo aberto e a inferência real do modelo precisam ser feitos
no computador do usuário.

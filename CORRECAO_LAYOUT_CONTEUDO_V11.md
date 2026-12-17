# v11 — Mesmo padrão visual para diálogos, habilidades e equipamentos

## Objetivo
Reutilizar o layout aprovado na tela de missões: manter o texto original do jogo e posicionar a tradução em português abaixo do respectivo bloco, sem etiquetas ao lado.

## Alterações
- Diálogos e missões continuam no modo somente abaixo.
- Habilidades passam a posicionar cada bloco reconhecido abaixo do original.
- Equipamentos e itens passam a posicionar cada linha/bloco abaixo do original, sem agrupar atributos diferentes.
- Inventário mantém o comportamento anterior.
- Se não houver espaço seguro abaixo, o posicionador pode deixar o item para o painel em vez de cobrir o texto original ou deslocar a tradução para o lado.

## Limites
A alteração muda a posição das traduções já reconhecidas; não garante que o OCR capture todas as descrições ou que a tradução esteja disponível offline. A validação final depende de capturas reais dessas telas no Toram Online.

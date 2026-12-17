# ToramPTBR v24 — OCR contextual e glossário

## Base e compatibilidade
- Baseado no pacote v23.
- Mantém o mecanismo OPUS-MT e a direção inglês → português brasileiro.
- Mantém o comportamento de exibir o texto original e a tradução abaixo.
- Não altera instalação do PyTorch, cache do modelo ou configuração CUDA.

## Alterações desta versão
- Ampliação do glossário com termos observados nas capturas: Holy Stone,
  Item Search, Tomte Pavilion: Entrance, menus, equipamento e mensagens.
- Proteção de nomes próprios conhecidos: Lefina, Santabby, Navida, Tomte
  e Santa Potum.
- Filtro conservador para impedir que caminhos do Windows, URLs e alguns
  identificadores externos sejam enviados como texto do jogo.
- Teste de regressão para os novos termos e para a presença do filtro.

## Validação
- O ZIP de origem foi aberto e reempacotado.
- A estrutura do ZIP e a sintaxe Python dos arquivos foram verificadas
  durante a geração.
- Não foi possível executar um teste dentro do Toram Online nesta sessão.
  O OCR real depende da resolução, escala, idioma do Tesseract e da tela
  capturada; valide diálogos, missões, inventário, status e equipamentos.
- O filtro de caminhos é intencionalmente conservador e não substitui
  validação visual em jogo.

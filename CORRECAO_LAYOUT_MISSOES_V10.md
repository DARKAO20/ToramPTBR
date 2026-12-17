# Correção de layout das missões — v10

## Problema corrigido
As traduções da tela de missão eram criadas por linha e o posicionador podia colocá-las ao lado do inglês. Isso deixava a tela poluída e podia separar frases do mesmo parágrafo.

## Alterações
- O OCR agora agrupa `[Goal]` com o objetivo em uma única unidade.
- O OCR agrupa `[Description]` e todas as linhas da descrição em um único bloco de texto.
- A tradução de cada bloco da tela de missões é configurada para aparecer abaixo da caixa original.
- O texto português é quebrado em linhas pelo compositor conforme a largura disponível, sem criar uma etiqueta por linha original.
- As demais categorias e o comportamento anterior foram preservados.

## Verificação
- Compilação Python (`compileall`): aprovada.
- Testes focados de missões, posicionamento e estabilidade de diálogos: 28 aprovados.
- Captura de teste da janela de missão: o OCR produziu um único bloco para o objetivo e um único bloco para a descrição completa.
- Simulação de posicionamento da captura: 5 traduções posicionadas abaixo dos respectivos textos originais; nenhuma sobra.
- A interface do jogo em execução no Windows ainda precisa de validação pelo usuário.

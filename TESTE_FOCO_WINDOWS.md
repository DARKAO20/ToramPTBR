# Teste de foco, click-through e posição no Windows

## Preparação
1. Instale o Python 3.11+ (python.org) e o Tesseract (https://github.com/UB-Mannheim/tesseract/wiki).
2. Extraia o ZIP numa pasta nova e dê duplo clique em `rodar.bat` (a primeira vez baixa as bibliotecas).

## Parte A: com o Bloco de Notas (sem risco para a conta)
1. Abra o Bloco de Notas, escreva algumas linhas em inglês, deixe espaço entre elas e **salve** o arquivo.
2. No tradutor, em *Janela do jogo*, clique em *Atualizar lista* e escolha o Bloco de Notas.
3. Clique em *Iniciar*. Depois dê duplo clique em `testar_foco.bat` e volte ao Bloco de Notas.
   (As etiquetas ficam escondidas enquanto uma janela do tradutor estiver em uso.)
4. Em 90 segundos, faça:

| # | Ação | Esperado |
|---|---|---|
| 1 | Digite sem parar enquanto traduções aparecem | Nenhuma letra se perde, o cursor não some |
| 2 | Clique em cima de uma etiqueta | O clique chega ao Bloco de Notas |
| 3 | Apague uma linha | A etiqueta dela some em cerca de 1 segundo |
| 4 | Role o texto | Etiquetas antigas somem e voltam na posição nova |
| 5 | Ctrl+Alt+M | Alterna entre etiquetas e painel, sem perder o foco |
| 6 | No modo painel, arraste o painel e continue digitando | A digitação continua no Bloco de Notas |
| 7 | Ctrl+Alt+L e clique sobre o painel | O clique atravessa; Ctrl+Alt+L de novo destrava |
| 8 | Ctrl+Alt+H | Oculta e mostra |
| 9 | Minimize o Bloco de Notas | Nada fica na tela |

O arquivo `resultado_foco.txt` deve terminar em **PASSOU**.

## Parte B: no Toram, em modo janela
Repita (volte a *Detectar o Toram automaticamente*). Verifique principalmente:
- andar e usar habilidades pelo teclado enquanto as traduções aparecem;
- clicar em botões do jogo que estejam sob uma etiqueta;
- redimensionar o painel pelo canto (ponto de maior risco);
- escala do Windows em 100% e em 125% ou 150%: as etiquetas continuam ao lado do texto certo;
- se alguma etiqueta cobre ícone ou barra. Se cobrir, marque a área como *Ignorar* em
  *Definir regiões*: áreas ignoradas nunca são cobertas.

## O que me enviar
- `resultado_foco.txt` e o número dos itens que falharam;
- `%APPDATA%\ToramPTBR\toram_ptbr.log`;
- uma **foto com o celular** da tela: prints não mostram as janelas do tradutor.

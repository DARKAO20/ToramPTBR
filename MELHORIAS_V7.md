# ToramPTBR v7 — banco inteligente e diagnóstico OCR

## O que mudou

- Diagnóstico visual opcional: ao ativar a opção na aba **Diagnóstico**, o programa guarda apenas o recorte da região que não foi reconhecida (ou em que ocorreu uma falha OCR). As imagens ficam em `%APPDATA%/ToramPTBR/diagnostico_ocr`, com limite de 80 arquivos e proteção contra gravações repetidas.
- Privacidade: a gravação vem desativada por padrão; nada é enviado para a internet. As capturas podem conter texto do jogo, então revise-as antes de compartilhar.
- Sugestões de correções parecidas: o banco pode encontrar grafias próximas, mas não aplica traduções aproximadas automaticamente. Isso evita confundir termos com significados diferentes.
- Classificação ampliada de itens e atributos de equipamentos.
- Memória de diálogos e traduções já existentes continua usando cache e correções locais; não exige chamadas externas quando a tradução já está salva.
- Catálogo Coryn, pacotes comunitários, glossário e overlay preservados.

## Como usar o diagnóstico

1. Abra a aba **Diagnóstico**.
2. Marque **Guardar imagens das regiões que o OCR não conseguir ler**.
3. Use o jogo normalmente. O programa registra recortes sem texto ou com falha de OCR.
4. Para desligar, desmarque a opção. As imagens ficam na pasta de dados local do ToramPTBR.

A captura não garante que todo texto seja reconhecido; ela cria material concreto para investigar falhas. A qualidade final ainda precisa ser confirmada no Windows com o Toram aberto.

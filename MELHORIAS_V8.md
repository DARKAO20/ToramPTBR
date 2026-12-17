# ToramPTBR v8 — melhorias

1. **Contexto:** glossário específico por categoria e preservação do contexto durante a tradução de diálogos e textos longos.
2. **Estabilidade temporal:** blocos OCR abaixo de 82% são confirmados numa segunda leitura; a zona é relida no ciclo seguinte sem exigir mudança adicional na imagem. Blocos acima desse limite aparecem imediatamente.
3. **Qualidade:** pontuação conservadora classifica blocos como confiáveis, para revisar ou não reconhecidos. Fragmentos claramente suspeitos não seguem para tradução.
4. **Glossário por categoria:** `termos_por_categoria` é compatível com glossários antigos; os campos antigos continuam aceitos.
5. **Offline:** integração opcional com Argos Translate. Requer instalação da biblioteca e pacote de idioma inglês-português; não inclui o modelo no ZIP.
6. **Laboratório:** botão na aba Diagnóstico para selecionar imagem local e conferir o OCR e a classificação.
7. **Controles:** opção para habilitar/desabilitar filtragem de blocos OCR suspeitos; velocidade, ampliação e confiança já configuráveis na interface.

## Limitações verificadas

- A interface Qt real e o Toram Online não foram executados neste ambiente.
- Argos e seus modelos não vêm embutidos; precisam ser instalados à parte.
- A suíte completa tem falhas preexistentes de temporização/extração de texto em `test_exibicao.py` e no cenário de interface. Não considerar isso como teste Windows aprovado.

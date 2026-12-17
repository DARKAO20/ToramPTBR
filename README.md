# ToramPTBR

Tradutor de tela do **Toram Online (PC/Steam)** para português brasileiro. O aplicativo captura o texto visível, reconhece com OCR e exibe a tradução em uma sobreposição, mantendo o jogo separado do processo de tradução.

> Projeto comunitário não oficial. Não é afiliado, patrocinado ou endossado pela ASOBIMO.

## Recursos

- OCR da tela e de regiões configuráveis.
- Texto original preservado com tradução em sobreposição ou painel.
- Glossário Toram, cache SQLite e memória de correções.
- Perfis de OCR e reconhecimento especializado para diálogos, missões, inventário, habilidades e equipamentos.
- **OPUS-MT local como provedor padrão** em novas instalações: depois de baixar o modelo, a tradução ocorre no próprio computador.
- Provedores externos opcionais: Google (endpoint não oficial), MyMemory, Apertium, DeepL, Azure e LibreTranslate.
- Argos Translate como alternativa offline opcional.

## Requisitos

- Windows 10/11 (o foco principal de suporte).
- Python 3.11 ou superior para executar a partir do código.
- Tesseract OCR instalado e acessível; o caminho pode ser configurado na interface.
- Internet na primeira utilização do OPUS-MT para baixar o modelo do Hugging Face. Depois do download, a inferência é local.
- Espaço em disco para dependências e pesos do modelo OPUS-MT (o tamanho pode variar).

## Executar pelo código

1. Instale Python 3.11+ com o Python Launcher (`py`).
2. Extraia/clona o repositório.
3. Execute `rodar.bat`.

O script cria um ambiente virtual e verifica as dependências antes de iniciar. Ele só executa a instalação pelo pip quando detecta alguma biblioteca ausente, evitando repetir a verificação/instalação completa em toda abertura. Quando o provedor configurado é `opus`, também verifica as bibliotecas de `requirements-opus.txt`.

Se você atualizar manualmente as versões das dependências, execute os comandos de instalação abaixo dentro do ambiente `.venv`.

Para instalar manualmente:

```powershell
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-opus.txt
python main.py
```

## Provedor de tradução: OPUS-MT e modo automático

O padrão de uma instalação nova é **OPUS-MT local**, usando `Helsinki-NLP/opus-mt-tc-big-en-pt` com o prefixo `>>pob<<` para português brasileiro. Na aba **Tradução**, escolha OPUS-MT para manter o processamento local.

A opção **Automático** é um modo separado: tenta Argos Translate local quando disponível e depois provedores externos (Google, Apertium e MyMemory; Azure, DeepL e LibreTranslate podem ser incluídos conforme a configuração). Portanto, Automático não significa “OPUS-MT com fallback”; para tradução local pelo OPUS, selecione OPUS-MT.

O modelo é carregado sob demanda na primeira tradução e os pesos ficam no cache local do Hugging Face/Transformers. Não é necessário incluir o modelo no repositório. A primeira utilização precisa de internet para baixar os arquivos; depois, a inferência é local.

Para GPUs NVIDIA, instale uma versão do PyTorch compatível com o driver e CUDA do computador, seguindo as instruções oficiais do PyTorch. Sem CUDA, o modelo usa CPU. Não remova o cache do modelo para atualizar o programa.

## Privacidade e dados locais

Configurações, banco SQLite, cache, histórico e logs são gravados na pasta de dados do usuário (normalmente `%APPDATA%\ToramPTBR`), não precisam ser versionados no Git.

- Com OPUS-MT, o texto é processado localmente depois do download do modelo.
- Ao selecionar um provedor externo ou o modo Automático, o texto reconhecido pode ser enviado ao serviço escolhido.
- Chaves de API são armazenadas localmente sem criptografia; proteja o acesso à conta do Windows.
- A opção de privacidade do chat impede o envio de mensagens do chat a provedores externos.

## Testes

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Os testes automatizados não substituem a validação no Windows com o Toram aberto. Compatibilidade de captura, foco, sobreposição e desempenho deve ser conferida no computador de uso.

## Estrutura

- `captura/`: captura da janela e regiões.
- `reconhecimento/`: OCR e filtros.
- `traducao/`: provedores, OPUS-MT e glossário.
- `banco/`: cache, correções e catálogo local.
- `nucleo/`: pipeline e atalhos.
- `overlay/`: sobreposição e posicionamento.
- `interface/`: interface PySide6.
- `configuracoes/`: preferências locais.

## Limitações e aviso

O OPUS-MT foi treinado para tradução geral; nomes próprios e termos específicos de Toram podem exigir correções no glossário. O OCR depende da legibilidade, escala e configuração da tela. Provedores externos podem impor limites, indisponibilidade ou custos.

O projeto apenas lê a tela e apresenta traduções; ainda assim, o uso não foi aprovado oficialmente pela ASOBIMO. Consulte os termos aplicáveis e use por sua conta e risco.

## Licença e atribuições

A licença deste repositório e a compatibilidade de redistribuição das dependências/modelos devem ser verificadas antes de declarar uma licença geral para todo o pacote. O modelo OPUS-MT possui seus próprios termos de licença e atribuição; consulte a página do modelo no Hugging Face.

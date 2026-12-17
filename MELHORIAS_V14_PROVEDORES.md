# ToramPTBR v14 — provedores adicionais

Esta versão parte da v13 e preserva o OCR, banco local, glossário, catálogo Coryn e a persistência dos diálogos.

## Novos serviços

- **Apertium**: integração com a API pública, sem chave. A disponibilidade do serviço e do par inglês→português pode variar; não é uma cota ilimitada garantida.
- **Microsoft Translator (Azure)**: integração opcional. Exige chave de um recurso Translator criado na conta Azure. Informe também a região se o recurso exigir. A existência de uma franquia gratuita depende da oferta/conta/região atuais; não é ativada automaticamente e não há chave embutida no programa.

## Modo Automático

Ordem de tentativa: Argos local (somente se a biblioteca estiver instalada), Google público não oficial, Apertium, MyMemory, Azure (se a chave estiver configurada), DeepL (se a chave estiver configurada) e LibreTranslate (se houver servidor configurado). O orquestrador mantém o último provedor que respondeu. Os serviços públicos podem limitar ou interromper pedidos.

## Argos offline

Para habilitar o motor local, instale `requirements-offline.txt` e instale um pacote de idioma inglês→português no gerenciador de modelos do Argos. O modo local não consome cota de API, mas requer o modelo no computador e pode ter qualidade/velocidade diferentes dos serviços online.

## Privacidade e custos

As frases reconhecidas podem ser enviadas aos provedores externos ativos no modo Automático. Para não enviar texto à internet, selecione Argos (com modelo instalado) ou Só glossário. Azure e DeepL podem exigir cadastro/chave e podem gerar cobrança conforme o plano escolhido. O aplicativo não inclui credenciais.

## Testes

Os novos testes usam respostas simuladas e não consomem cotas. Testes de OCR/overlay dependem do ambiente gráfico, Tesseract e fontes do sistema; falhas nesses testes não indicam falha dos novos adaptadores de tradução.

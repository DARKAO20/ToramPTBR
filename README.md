# Atualização v25\n\nConsulte `MELHORIAS_V25_DIALOGOS_MISSOES_INVENTARIO.md`.\n\n# Atualização v24

Consulte `MELHORIAS_V24_OCR_CONTEXTO.md` para as alterações desta versão.

# Toram PT-BR

Lê os textos visíveis do Toram Online e mostra a tradução em português numa janela flutuante.
Não modifica arquivos, não injeta DLL, não lê memória e não envia comandos ao jogo.

## Gerar o instalador (uma única vez)
1. Instale o **Python 3.11+** (python.org, com o "py launcher").
2. Instale o **Tesseract OCR** para Windows (instalador da UB Mannheim:
   https://github.com/UB-Mannheim/tesseract/wiki). Para outros idiomas além do inglês, marque-os na instalação.
3. Instale o **Inno Setup 6** (https://jrsoftware.org/isinfo.php).
4. Dê duplo clique em `construir.bat`.
5. Execute `Saida\ToramPTBR-Instalador.exe`.

Depois disso não é preciso terminal. O Tesseract vai junto no instalador.

## Uso
1. Abra o Toram no modo **janela** (tela cheia exclusiva pode esconder a janela flutuante).
2. Na aba **Tradução**, escolha o serviço e clique em *Testar serviço*.
3. Para testar a leitura geral, deixe as regiões vazias: o programa analisa a janela inteira.
   Se quiser mais velocidade e precisão em uma tela específica, defina regiões para diálogo,
   missão, inventário ou descrição de item.
4. Clique em **Iniciar** e volte para o jogo.

## Como as traduções aparecem
- **Perto do texto original** (padrão): etiquetas transparentes ao lado ou abaixo de cada texto.
  Os cliques atravessam. O que não couber vai para o painel (opção na aba Sobreposição).
- **Painel lateral**: uma janela única, que pode ser arrastada, redimensionada e travada.

Ctrl+Alt+M alterna os dois modos. Fonte, tamanho, cores e opacidade ficam na aba Sobreposição.
As etiquetas desviam de textos, de áreas com muitos detalhes (ícones, barras) e das regiões
marcadas como ignoradas. Essa detecção é aproximada. Elas somem enquanto uma janela do
tradutor está em uso.

Teste no Windows: veja `TESTE_FOCO_WINDOWS.md`. `rodar.bat` abre o programa sem instalar.

Atalhos padrão: Ctrl+Alt+P (iniciar/pausar), Ctrl+Alt+S (parar), Ctrl+Alt+H (ocultar),
Ctrl+Alt+T (traduzir agora), Ctrl+Alt+L (travar), Ctrl+Alt+M (alternar modo). Podem ser trocados na aba Atalhos.

As janelas do tradutor são excluídas da captura de tela, para o OCR não ler a própria tradução.
Por isso elas também não aparecem em prints nem em gravações.

## Serviços de tradução
- **Google**: sem chave, endpoint não oficial; pode parar de funcionar ou limitar pedidos.
- **DeepL**: oficial, exige chave da API.
- **LibreTranslate**: servidor próprio ou público (alguns exigem chave).
- **OPUS-MT local**: modelo neural inglês→português executado no PC; requer baixar o modelo na primeira utilização (aprox. 465 MB de pesos) e instalar `requirements-opus.txt`.
- **Argos Translate**: motor offline alternativo, com pacote de idioma instalado.
- **Só glossário**: traduz apenas botões e menus cadastrados, sem internet.

## Quando o app pede uma tradução de novo
As traduções concluídas ficam no cache SQLite local e são reutilizadas nas próximas sessões
(se **Usar cache local** estiver marcado). O provedor aplica intervalo entre pedidos para evitar
rajadas. Falhas temporárias comuns são repetidas com espera crescente. Quando o Google responde
com limite de pedidos (HTTP 429), o app respeita `Retry-After` quando informado; caso contrário,
aguarda a partir de 5 minutos, aumentando a espera se o limite continuar, e tenta novamente
quando o texto ainda estiver visível. *Traduzir agora* (Ctrl+Alt+T) solicita uma nova tentativa.

O Google usado aqui é um endpoint público não oficial: o controle de frequência reduz bloqueios,
mas não garante acesso ilimitado nem impede limites impostos pelo próprio Google. Para ter outro
serviço, selecione DeepL com uma chave de API ou configure um servidor LibreTranslate na aba
Tradução; a troca não é automática porque esses serviços exigem credenciais/servidor próprios.

## Dados e privacidade
Configurações, cache, histórico e logs ficam em `%APPDATA%\ToramPTBR`. As chaves de API são salvas
sem criptografia nesse local. O texto reconhecido, inclusive o chat, é enviado ao serviço escolhido.

## Regras do jogo
A ferramenta só lê a tela, mas a ASOBIMO não a aprovou. Leia os termos
(https://store.steampowered.com/eula/1827180_eula_0) e use por sua conta e risco.

## Desenvolvimento
    pip install -r requirements-dev.txt
    python main.py
    python -m pytest

| Pasta | Conteúdo |
|---|---|
| captura/ | janela do jogo, captura, regiões, detecção de mudanças |
| reconhecimento/ | OCR e filtro de confiança |
| traducao/ | serviços, glossário, validação |
| banco/ | cache e histórico (SQLite) |
| nucleo/ | integração em segundo plano e atalhos |
| overlay/ | posicionamento, desenho das etiquetas e janelas flutuantes |
| interface/ | janela principal PySide6 |
| ferramentas/ | monitor de foco para o teste no Windows |

Para trocar o motor de OCR, crie uma classe com o mesmo método `reconhecer` de `MotorTesseract`.

## Roteiro de teste no jogo (etapa 9)
- [ ] A janela do Toram é detectada
- [ ] Diálogo de NPC, missão, inventário e descrição de habilidade são lidos
- [ ] A janela flutuante não é relida pelo OCR
- [ ] Atalhos funcionam com o jogo em foco
- [ ] Regiões continuam alinhadas após mudar a resolução
- [ ] Escala do Windows em 125%/150% não desloca a captura

Em caso de erro, envie capturas de tela do jogo e o arquivo `toram_ptbr.log`.

### Posicionamento no inventário

Quando uma região de leitura estiver marcada com a categoria **inventário**, as traduções
só serão desenhadas abaixo do texto original. Se não houver espaço livre sem tocar em
outro texto ou ícone, a tradução será encaminhada ao painel lateral. Isso evita que o
nome, a quantidade ou a descrição de um item sejam encobertos por uma etiqueta lateral.

As áreas ocupadas pelas próprias etiquetas também são mascaradas antes do OCR, mesmo
quando o Windows informa que a janela foi excluída da captura. Isso evita que uma
tradução apareça como se fosse texto original no ciclo seguinte.


## Ajustes desta versão para teste (OCR inteligente)

- Sem regiões personalizadas, o programa lê a janela inteira do Toram (`tela / geral`).
  Se quiser focar apenas em uma área, desenhe regiões na aba Início; regiões "ignorar"
  continuam excluídas da leitura.
- A atualização padrão foi reduzida de 1,0 s para 0,6 s. O OCR aguarda a estabilização
  da imagem, mas libera a leitura após no máximo 1,0 s em telas com animação constante.
- Fragmentos isolados de até 3 letras são descartados, exceto abreviações e rótulos comuns
  (HP, MP, ATK, DEF, EXP, Lv, Buy, Use, OK etc.). Frases compostas como "I can" continuam
  elegíveis. Isso reduz falsos positivos como "CAS", "Sy" e "meu"; nomes próprios curtos
  incomuns podem ser filtrados e devem ser conferidos no teste.
- As traduções continuam assíncronas: uma tradução pronta pode aparecer sem esperar as
  outras. O cache evita pedir de novo textos já traduzidos.

Para o primeiro teste, deixe a lista de regiões vazia para ler a tela inteira. Se o OCR
misturar elementos de áreas diferentes, crie regiões separadas para diálogo, inventário
ou chat. A leitura de tela inteira pode consumir mais CPU que regiões específicas.


## Serviços de tradução alternativos

Na aba **Tradução**, escolha o serviço e clique em **Salvar configurações**:

- **MyMemory (gratuito, sem chave):** alternativa pronta para usar quando o Google atingir o limite. Tem cota gratuita e limites próprios; não é ilimitado.
- **DeepL:** selecione e informe uma chave da API DeepL válida (Free ou Pro, conforme sua conta).
- **LibreTranslate:** selecione e informe o endereço de uma instância LibreTranslate acessível; algumas instâncias também exigem chave.

Para testar, selecione o serviço, clique em **Testar serviço** e depois salve. A mudança de serviço não apaga o cache existente; como o cache identifica o provedor, as traduções serão armazenadas separadamente.

## Novidades desta versão

- **Serviço Automático:** em Tradução > Serviço, escolha `Automático (Google + alternativas)`.
- O programa tenta Google primeiro e passa para MyMemory quando o serviço falha ou limita pedidos.
- DeepL entra na sequência somente se uma chave de API estiver preenchida.
- LibreTranslate entra na sequência somente se houver chave ou endereço de servidor diferente do padrão local.
- Depois de uma tradução bem-sucedida, o programa prioriza o último provedor que funcionou. A cada cinco minutos de uso, volta a testar o provedor principal para detectar recuperação.
- Se todos falharem, a mensagem informa os erros e respeita o maior `Retry-After` informado pelos serviços.
- O botão **Testar serviço** informa qual provedor respondeu.

### Recursos que já estavam disponíveis e foram preservados

- Glossário editável na aba Glossário (termos preservados, termos traduzidos e rótulos fixos).
- Personalização de tamanho, cor, opacidade, posição e modo de exibição das traduções na aba Sobreposição.
- Leitura especial da caixa de diálogo da história no topo da tela, além dos filtros de OCR para reduzir falsos positivos.
- Cache local SQLite, fila de tradução em segundo plano e tentativas após falhas temporárias.

### Observações

Os provedores externos têm cotas, limites e políticas próprias. A opção Automático reduz interrupções, mas não garante tradução ilimitada. DeepL requer chave de API e LibreTranslate requer um servidor ativo. O modo automático não envia dados para serviços que não estejam configurados, exceto Google e MyMemory.

### Estabilidade das traduções na tela
O pipeline preserva uma tradução já concluída quando uma leitura isolada do OCR falha, desde que os pixels do texto original ainda estejam na mesma posição. Quando o texto realmente desaparece ou é substituído, a legenda antiga é retirada.

## Melhorias recentes de reconhecimento e glossário

- O OCR mantém a leitura principal em PSM 11 e, quando a captura retorna vazia ou
  muito curta, tenta uma segunda leitura em PSM 6. A alternativa só é usada se
  recuperar mais texto, reduzindo o risco de substituir uma leitura boa por ruído.
- O fallback vale também para regiões configuradas como inventário, habilidades,
  equipamentos, menus, missões e para a captura geral.
- O glossário padrão foi ampliado com rótulos de telas e termos recorrentes de RPG/Toram.
- O glossário continua editável pela interface; termos fixos são protegidos durante
  a tradução para manter consistência.


### Filtro de ruído durante diálogos da história
Quando o detector identifica a caixa escura de diálogo no topo e a leitura focada consegue reconhecer seu conteúdo, somente o texto dessa caixa é mantido nessa captura. Palavras reconhecidas no cenário fora da caixa deixam de virar legendas aleatórias. Em menus e demais telas, o OCR geral continua ativo.

### Glossário do inventário e equipamentos

O glossário inclui traduções fixas para rótulos do inventário (como **Add a Slot**,
**Favorites**, **Use**, **Lock** e **Discard**) e termos de descrição de itens
(como **Restores**, **Max Stack** e **Can be processed into**). Siglas e atributos
como HP, MP, ATK e DEF são preservados. Para obter melhor leitura, configure regiões
separadas para inventário, equipamentos e habilidades, usando a categoria adequada.

### Estabilidade de textos longos

O pipeline agora tolera pequenas variações de OCR em frases longas, reutilizando a tradução pronta quando a caixa reconhecida continua na mesma posição. Também espera duas leituras consecutivas sem evidência visual antes de remover uma legenda longa. A primeira tradução de um texto ainda depende da latência do provedor e da conexão.

## Glossário ampliado (habilidades, equipamentos, missões e sistema)
A versão inclui termos padronizados para as telas de habilidades, atributos/equipamentos, objetivos e recompensas de missões, ferreiro/síntese, chat e mensagens de sistema. Para melhor leitura, configure regiões com a categoria correspondente (habilidades, equipamentos, missões, menus, chat ou sistema). O glossário pode ser editado pela interface e seus termos podem ser ajustados conforme a terminologia preferida.

### Reconhecimento automático de telas

A captura em região `geral` pode identificar automaticamente telas de habilidades, inventário, equipamentos, missões, chat, menus e monstros por pistas textuais do OCR. A classificação é conservadora: quando não há evidência suficiente ou há empate, mantém `geral`. Regiões personalizadas continuam tendo prioridade.


## Melhorias desta versão

- Perfis rápidos de desempenho: Rápido, Equilibrado e Qualidade. Os perfis ajustam intervalo de captura, ampliação do OCR e confiança mínima; as demais preferências são preservadas.
- Aba Diagnóstico com os últimos registros locais, duração das leituras OCR, categoria detectada e falhas de tradução. O log registra metadados e motivos de erro, não o conteúdo completo das conversas.
- Retirada mais confiável de uma tradução antiga quando um texto novo aparece na mesma posição, inclusive em adaptadores OCR que não fornecem largura/altura da caixa.
- Mantidos o classificador conservador de telas, glossário editável, cache, divisão de diálogos longos e alternância automática de provedores.

Os perfis não fazem o OCR reconhecer texto que esteja ilegível na imagem: para maior precisão, use Qualidade; para reduzir consumo, use Rápido.


## Banco offline do Coryn Club

A aba **Banco Toram** permite baixar manualmente o catálogo público da API oficial do Coryn Club (itens, monstros e mapas). A sincronização acontece somente quando o usuário clica em **Baixar / atualizar banco**; durante o jogo, as pesquisas são feitas no SQLite local e não consultam o site.

O catálogo do Coryn Club fornece principalmente dados em inglês, não traduções PT-BR prontas. Quando o ToramPTBR traduz pela primeira vez o nome exato de uma entidade importada, grava a tradução junto ao registro. Nas próximas leituras, usa essa tradução local antes de chamar qualquer serviço externo. Traduções do glossário e correções manuais continuam disponíveis.

A API é somente leitura e documenta endpoints de itens, monstros e mapas, com limite máximo de 100 resultados por página. Consulte https://coryn.club/api/ e mantenha a atribuição ao Coryn Club. A sincronização requer internet; o catálogo já baixado continua disponível offline. Quests, habilidades e textos de história não fazem parte dos três endpoints documentados e não são incluídos nesta primeira integração.

## Melhorias de OCR para a tela de habilidades

A leitura de habilidades agora reconhece o cabeçalho isolado `Skill`/`Skills` como pista para ativar o perfil específico da tela. Nesse perfil, além da leitura padrão, o OCR faz tentativas complementares em modos de bloco/coluna e em versões com contraste e nitidez realçados. As leituras são combinadas por posição para recuperar descrições sem duplicar nomes já reconhecidos. Essas tentativas são locais e não consomem pedidos de tradução por si só.

Os testes automáticos dessa etapa ficam em `tests/test_ocr_habilidades.py`. Para conferir no jogo, abra a aba de habilidades e verifique se o nome e o parágrafo de descrição aparecem como traduções separadas, sem desaparecerem enquanto a tela permanece aberta.


## Compartilhar correções (v5)

A aba **Correções** permite exportar e importar pacotes comunitários em JSON. Os pacotes compartilham apenas pares de texto original/tradução e categoria, podem ser usados offline e são validados antes da importação. Consulte `MELHORIAS_PARA_TESTAR.md` para o roteiro.


## Atualização v6

Consulte `MELHORIAS_V6.md` para as alterações de OCR de habilidades, estabilidade de legendas e resultados dos testes focados.

## v8 — qualidade OCR, glossário contextual e Argos offline

- O OCR agora avalia fragmentos suspeitos antes de enviá-los ao tradutor e registra blocos de confiança intermediária no log.
- Leituras de baixa confiança podem ser confirmadas em dois ciclos OCR consecutivos; blocos de alta confiança não sofrem atraso.
- O glossário aceita `termos_por_categoria` para vocabulário distinto em habilidades, equipamentos, itens, missões e monstros.
- Argos Translate é um provedor offline opcional. Instale `requirements-offline.txt` e os modelos de idioma necessários; a disponibilidade depende desses modelos instalados.
- A aba Diagnóstico inclui o Laboratório OCR para testar capturas locais, sem enviar imagens à internet.
- A opção de filtragem de baixa confiança fica na aba OCR.

Consulte `LABORATORIO_OCR.md` para instruções.

## Provedores de tradução (v14)

Consulte `MELHORIAS_V14_PROVEDORES.md` para configurar Apertium, Microsoft Translator/Azure e Argos offline, além dos limites e cuidados de privacidade do modo Automático.

## OCR adaptativo v16

Na v16, inventário, equipamentos, itens, menus e monstros recebem uma segunda leitura com contraste/nitidez e segmentações alternativas somente quando a primeira leitura parece incompleta ou pouco confiável. As leituras são combinadas por posição para reduzir duplicações. O recurso complementa — não substitui — as regiões personalizadas, o OCR especializado de habilidades/missões e o filtro contra fragmentos. Consulte `MELHORIAS_V16.md` para limites conhecidos e resultados dos testes.


### Teste experimental do OPUS-MT
Na aba Tradução, selecione **OPUS-MT (modelo neural local)** e clique em **Testar serviço**. Na primeira execução, o programa precisa de internet para baixar o modelo do Hugging Face; depois, a inferência é local. O modelo tem licença CC-BY-4.0 e deve ser atribuído ao projeto OPUS-MT. A qualidade para termos específicos do Toram ainda precisa ser avaliada com capturas reais.

Instalação opcional: `pip install -r requirements-opus.txt`. Para usar a RTX NVIDIA, instale a versão do PyTorch com CUDA compatível com seu driver conforme as instruções oficiais do PyTorch.



## Versão 22 — glossário Toram ampliado e memória comunitária

Esta versão amplia o vocabulário específico de combate e habilidades, incluindo termos
como **Tumble**, **Stun**, **Knockback** e **Guard Break**. A proteção do glossário usa
limites de palavra para evitar alterações dentro de palavras maiores.

A aba **Correções** já oferece memória persistente no SQLite: correções manuais têm
prioridade, e podem ser exportadas/importadas em pacotes JSON. Antes de incorporar um
pacote recebido de outra pessoa, revise as traduções para evitar erros ou conteúdo
indesejado.

A memória de correções não treina automaticamente o OPUS-MT; ela faz o programa
reutilizar traduções corrigidas para os mesmos textos.


## v23 — status e equipamentos

Consulte `MELHORIAS_V23_STATUS_EQUIPAMENTOS.md` para os novos termos, categorias e limitações conhecidas.

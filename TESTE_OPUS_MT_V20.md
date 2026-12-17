# ToramPTBR v20 — teste experimental OPUS-MT

## O que foi adicionado
- Provedor opcional `OPUS-MT (modelo neural local)`.
- Modelo `Helsinki-NLP/opus-mt-tc-big-en-pt` (inglês → português brasileiro, prefixo `>>pob<<`).
- Carregamento sob demanda: o modelo só é baixado quando o provedor é testado/usado.
- Inferência local após o download; não envia o texto para uma API de tradução.
- Continua existindo a seleção dos demais provedores; o OPUS não substitui automaticamente Google/DeepL.

## Instalação no Windows
1. Faça backup da versão anterior e extraia a v20 em pasta nova.
2. Abra o terminal nessa pasta e execute `pip install -r requirements-opus.txt`.
3. Se quiser usar a RTX NVIDIA, instale primeiro a versão CUDA do PyTorch adequada ao driver, seguindo https://pytorch.org/get-started/locally/.
4. Abra o ToramPTBR, vá em Tradução, selecione `OPUS-MT (modelo neural local)` e clique em `Testar serviço`.
5. Na primeira utilização, mantenha a internet ligada para baixar os arquivos do modelo do Hugging Face. Depois o modelo fica em cache local.

## Atenção
- O repositório do modelo informa licença CC-BY-4.0; mantenha a atribuição ao OPUS-MT/Helsinki-NLP ao redistribuir.
- O download de pesos é grande (arquivo safetensors indicado em cerca de 465 MB; o tamanho baixado pode variar conforme os arquivos escolhidos pelo Transformers).
- Este ambiente de desenvolvimento não tem `transformers` instalado nem acesso de rede para baixar pesos. Portanto, a inferência real do modelo ainda NÃO foi executada aqui. Foram testados o carregamento sob demanda, a mensagem quando a dependência falta, a seleção do idioma e o fluxo de inferência com modelo simulado.
- A qualidade das traduções de Toram deve ser avaliada pelo usuário com as mesmas frases/capturas usadas para comparar Google e OPUS.

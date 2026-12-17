# ToramPTBR v22 — glossário especializado e memória de correções

Esta versão parte integralmente da v21, preservando o provedor OPUS-MT local,
os demais provedores, OCR, sobreposição, cache, banco Coryn e configurações.

## Glossário
- Amplia os termos relacionados a habilidades, interrupções, efeitos de combate,
  proração, guarda, refino e atributos.
- Mantém proteção por marcas e limites de palavra para reduzir substituições
  acidentais dentro de palavras maiores.
- O glossário continua editável pela aba Glossário e fica salvo nas configurações
  locais do usuário.

## Memória de correções
A memória persistente já existia na base v21 e foi preservada nesta versão:
- Correções manuais têm prioridade sobre glossário, cache e serviços externos.
- As correções ficam no banco SQLite local.
- A aba Correções permite cadastrar, editar, excluir, exportar e importar pacotes.
- Pacotes comunitários devem ser revisados antes de serem compartilhados.

## Importante
O glossário não é um treinamento do modelo OPUS-MT. Ele padroniza termos conhecidos
antes/depois da tradução. Frases novas ainda dependem do modelo ou de correção manual.
A terminologia pode variar conforme o contexto do jogo; revise os termos antes de
publicar pacotes comunitários.

## Testes
Foi adicionada uma suíte específica para os novos termos e para garantir que a
proteção não substitua partes de palavras. Os testes existentes do OPUS-MT e da
memória de correções foram mantidos.

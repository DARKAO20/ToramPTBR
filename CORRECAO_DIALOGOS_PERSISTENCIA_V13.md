# ToramPTBR v13 — Persistência de diálogos longos

## Problema observado
Em falas com mais de uma linha, o OCR às vezes reconhece o bloco completo e depois, em quadros seguintes, lê somente a primeira linha. A tradução completa era então substituída pela tradução do fragmento.

## Correção
- Um diálogo já traduzido é preservado quando a nova leitura é um fragmento menor e espacialmente sobreposto ao bloco anterior.
- A proteção também vale para falas completas com menos de 70 caracteres.
- Leituras parciais repetidas não substituem mais a fala completa após um número fixo de quadros.
- A tradução completa continua sendo exibida abaixo do original, conforme o layout aprovado.
- Uma leitura realmente diferente continua podendo substituir a fala anterior.

## Limites
A confirmação definitiva depende de executar o programa no Windows com o Toram Online, porque efeitos visuais, escala e temporização reais não são reproduzidos integralmente pelos testes automatizados.

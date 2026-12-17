# Resultados de testes — v11

- `python -m compileall -q .`: aprovado.
- Testes focados de layout, posicionamento, OCR de habilidades, diálogos, missões, glossário e classificação: 44 aprovados.
- Suíte ampliada (`pytest -q --ignore=tests/test_exibicao.py`): 182 aprovados, 4 falharam e 1 ignorado.

Falhas observadas na suíte ampliada:
- 1 cenário da interface aguardou etiquetas próximas ao texto; a expectativa antiga de posicionamento não acompanha todas as regras atuais de colocação abaixo.
- 3 falhas de OCR/integração em capturas sintéticas, com perda ou troca de palavras no início de frases (incluindo `Defeat` e `Talk`).

Não houve teste com o Toram Online em execução no Windows. A confirmação visual das telas de diálogo, habilidades e equipamentos ainda depende de capturas reais do usuário.

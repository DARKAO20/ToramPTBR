# ToramPTBR v21 — correção do ambiente OPUS-MT

O v20 iniciava o aplicativo dentro de `.venv`, mas a instalação manual com `py -m pip` podia instalar as bibliotecas no Python global. Assim, o teste no PowerShell mostrava tudo instalado, enquanto o aplicativo não encontrava as dependências.

Agora `rodar.bat` verifica o provedor salvo. Quando `opus` está selecionado, instala `requirements-opus.txt` dentro do mesmo `.venv` usado pelo aplicativo antes de iniciar. Os outros provedores não instalam PyTorch desnecessariamente.

## Como usar
1. Extraia o ZIP v21 em uma pasta nova.
2. Mantenha OPUS-MT selecionado nas configurações já salvas do ToramPTBR.
3. Inicie pelo `rodar.bat` (não abra `main.py` diretamente).
4. Aguarde a instalação no primeiro início. O download do modelo ainda ocorre na primeira tradução e exige internet.

O v21 não inclui os pesos do modelo.

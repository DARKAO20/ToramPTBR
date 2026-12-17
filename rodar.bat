@echo off
rem Abre o Toram PT-BR direto do codigo, sem gerar instalador.
cd /d "%~dp0"
where py >nul 2>nul || (echo Instale o Python 3.11 ou mais novo de python.org & goto erro)
if not exist .venv py -3 -m venv .venv || goto erro
call .venv\Scripts\activate.bat
python -m pip install -q -r requirements.txt || goto erro
rem O app usa este ambiente virtual; dependencias instaladas no Python global nao contam.
for /f "delims=" %%P in ('python -c "from configuracoes.config import carregar; print(carregar().provedor)"') do set PROVEDOR=%%P
if /i "%PROVEDOR%"=="opus" (
    if not exist requirements-opus.txt (echo Arquivo requirements-opus.txt nao encontrado & goto erro)
    echo Instalando dependencias do OPUS-MT no ambiente do ToramPTBR...
    python -m pip install -r requirements-opus.txt || goto erro
)
start "" pythonw main.py
exit /b 0
:erro
echo.
echo FALHOU. Copie as mensagens acima.
pause
exit /b 1

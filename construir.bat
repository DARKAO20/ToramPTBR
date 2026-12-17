@echo off
rem Duplo clique: instala dependencias, testa e gera o executavel e o instalador.
cd /d "%~dp0"
where py >nul 2>nul || (echo Instale o Python 3.11 ou mais novo de python.org & goto erro)
if not exist .venv py -3 -m venv .venv || goto erro
call .venv\Scripts\activate.bat
python -m pip install -r requirements-dev.txt || goto erro
set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
python -m pytest -q || goto erro
python -m PyInstaller --noconfirm ToramPTBR.spec || goto erro
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" ("%ISCC%" instalador.iss || goto erro) else (echo Inno Setup nao encontrado: use dist\ToramPTBR\ToramPTBR.exe)
echo.
echo Concluido.
pause
exit /b 0
:erro
echo.
echo FALHOU. Copie as mensagens acima.
pause
exit /b 1

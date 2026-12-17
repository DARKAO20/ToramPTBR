@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Execute rodar.bat primeiro. & pause & exit /b 1)
.venv\Scripts\python.exe -m ferramentas.monitor_foco
pause

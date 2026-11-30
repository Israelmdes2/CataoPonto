@echo off
cd /d "C:\Digitaly\EnvioCartaoPonto"
if not exist "logs" mkdir "logs"
"C:\Digitaly\EnvioCartaoPonto\.venv\Scripts\python.exe" manage.py senior-fluxo-001 > "logs\rpa.log" 2>&1
exit /b %ERRORLEVEL%

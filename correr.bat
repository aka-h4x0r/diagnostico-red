@echo off
if not exist "%~dp0reportes" mkdir "%~dp0reportes"
cd /d "%~dp0reportes"
py "%~dp0diagnostico_red.py" %*
pause

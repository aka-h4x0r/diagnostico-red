@echo off
where py >nul 2>nul && (echo Python ya esta instalado. Corre correr.bat & pause & exit /b 0)
winget install -e --id Python.Python.3.13
echo Cierra esta ventana y luego abre correr.bat
pause

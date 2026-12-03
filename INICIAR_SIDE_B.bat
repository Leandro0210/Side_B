@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if exist "..\side_b_venv_v021\Scripts\python.exe" set "PY=..\side_b_venv_v021\Scripts\python.exe"
if not exist "%PY%" (
  echo [SIDE B] Falta un entorno virtual congelado.
  echo Ejecuta: py -3.12 -m venv .venv
  echo Luego: .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
  goto :failure
)
"%PY%" -m pip check
if errorlevel 1 goto :failure
"%PY%" side_b_environment.py --check
if errorlevel 1 goto :failure
"%PY%" app_gradio.py
if errorlevel 1 goto :failure
exit /b 0
:failure
echo [SIDE B] No se pudo iniciar. Revisa el diagnostico y README.md.
pause
exit /b 1

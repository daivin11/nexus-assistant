@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente Python ausente. Siga a instalacao no README.md.
  pause
  exit /b 1
)
if not exist "frontend\dist\index.html" (
  echo Interface ainda nao compilada. Execute npm ci e npm run build em frontend.
  pause
  exit /b 1
)
echo NEXUS local - mantenha esta janela aberta durante o uso.
echo Para encerrar, pressione Ctrl+C nesta janela.
".venv\Scripts\python.exe" backend\run.py
if errorlevel 1 pause

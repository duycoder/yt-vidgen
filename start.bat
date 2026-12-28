@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
rem Already running? just open the browser.
netstat -ano | findstr /r /c:"127.0.0.1:18765 .*LISTENING" >nul
if not errorlevel 1 (
  echo vidgen dang chay - mo trinh duyet.
  start "" http://127.0.0.1:18765
  %SystemRoot%\System32\timeout.exe /t 2 >nul
  exit /b 0
)
start "" http://127.0.0.1:18765
title vidgen server - dong cua so nay de tat
rem Keep the selected interpreter when it has the web dependencies.
python -c "import fastapi, uvicorn, multipart" >nul 2>&1
if errorlevel 1 (
  py -3.12 app.py
) else (
  python app.py
)

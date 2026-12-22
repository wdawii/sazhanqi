@echo off
chcp 65001 >nul
cd /d "%~dp0tools"
set "PY=C:\Users\wdawe\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if not exist "%PY%" set "PY=python"
start "StoneAge 2.5 Demo Server" "%PY%" -m assetforge serve --port 8777
timeout /t 3 >nul
start "" http://127.0.0.1:8777/play

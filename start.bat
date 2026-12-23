@echo off
setlocal
cd /d "%~dp0"
if not exist tmp mkdir tmp
set "TEMP=%CD%\tmp"
set "TMP=%TEMP%"
set "PYTHONUTF8=1"
set "BROWSERFLAG=--open"
if /i "%~1"=="--no-browser" set "BROWSERFLAG="
if exist runtime\python.exe (
  runtime\python.exe app.py %BROWSERFLAG%
) else if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe app.py %BROWSERFLAG%
) else (
  py -3.12 app.py %BROWSERFLAG%
)
if errorlevel 1 pause

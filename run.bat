@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -3.14 -m venv .venv
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
if "%~1"=="" (
  start "" ".venv\Scripts\pythonw.exe" -m nbot
) else (
  ".venv\Scripts\python.exe" -m nbot %*
)

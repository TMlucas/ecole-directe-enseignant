@echo off
cd /d "%~dp0"
echo.
echo Installation du lien Ecole Directe
echo.

where py >nul 2>&1
if %errorlevel%==0 (
  py -3 -m venv .venv
) else (
  python -m venv .venv
)

if not exist ".venv\Scripts\python.exe" (
  echo.
  echo Python est introuvable.
  echo 1. Allez sur https://www.python.org/downloads/
  echo 2. Telechargez Python 3.11 ou plus recent
  echo 3. Au debut de l'installation, cochez Add python.exe to PATH
  echo 4. Relancez ce fichier installer.bat
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo L'installation a echoue. Gardez cette fenetre ouverte et envoyez-en une capture.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" scripts\preparer.py
echo.
echo Installation terminee.
pause

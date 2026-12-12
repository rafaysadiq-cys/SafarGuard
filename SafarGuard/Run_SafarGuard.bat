@echo off
cd /d "%~dp0"

if exist "App\SafarGuard.exe" (
    start "" "App\SafarGuard.exe"
    exit /b 0
)

if exist "SafarGuard.exe" (
    start "" "SafarGuard.exe"
    exit /b 0
)

if exist "..\.venv\Scripts\pythonw.exe" (
    start "" "..\.venv\Scripts\pythonw.exe" "main.py"
    exit /b 0
)

if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "main.py"
    exit /b 0
)

python -c "import customtkinter, sklearn, matplotlib, pandas, numpy" >nul 2>&1
if errorlevel 1 (
    echo Installing required Python packages...
    python -m pip install -r requirements.txt
)

start "" pythonw "main.py"
if errorlevel 1 (
    python "main.py"
)

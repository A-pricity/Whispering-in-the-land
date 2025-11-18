@echo off
echo Updating achievement definitions...
cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM Run the update script
python update_achievements.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Achievement definitions updated successfully!
) else (
    echo.
    echo Failed to update achievement definitions.
    exit /b 1
)

pause

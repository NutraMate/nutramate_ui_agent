@echo off
:: Enable error checking
setlocal enabledelayedexpansion

:: Define paths
set VENV_NAME=.venv
set REQUIREMENTS_FILE=nutramate_ui_agent\requirements.txt

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH.
    pause
    exit /b 1
)

:: Check if the .venv folder exists and delete it
if exist %VENV_NAME% (
    echo Found existing virtual environment folder "%VENV_NAME%". Deleting it...
    rmdir /s /q %VENV_NAME%
    if errorlevel 1 (
        echo Error: Failed to delete existing virtual environment folder.
        pause
        exit /b 1
    )
    echo Existing virtual environment deleted successfully.
)

:: Create the virtual environment
echo Creating virtual environment...
python -m venv %VENV_NAME%
if errorlevel 1 (
    echo Error: Failed to create virtual environment.
    pause
    exit /b 1
)

:: Activate the virtual environment
if exist %VENV_NAME%\Scripts\activate (
    call %VENV_NAME%\Scripts\activate
    echo Virtual environment activated.
) else (
    echo Error: Activation script not found. Virtual environment may not have been created correctly.
    pause
    exit /b 1
)

:: Check if requirements.txt exists
if not exist %REQUIREMENTS_FILE% (
    echo Error: Requirements file not found at "%REQUIREMENTS_FILE%".
    pause
    exit /b 1
)

:: Install requirements
echo Installing requirements...
pip install -r %REQUIREMENTS_FILE%
if errorlevel 1 (
    echo Error: Failed to install some or all requirements.
    pause
    exit /b 1
)

:: Success message
echo Environment setup complete. Requirements installed successfully.
pause

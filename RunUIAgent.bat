@echo off

REM Enable command display for debugging purposes

REM Path to the target application folder
set APPDATA_FOLDER=%APPDATA%\NedAI\NutramateUIAgent

REM Generic path to your Python environment's activation script
set ENV_PATH=%APPDATA_FOLDER%\.venv\Scripts\activate.bat

REM Name of the application
set APP_NAME=nutramate_ui_agent

REM Display paths to confirm they are set correctly
:: echo Activating environment at: %ENV_PATH%
:: echo Running Application at: %APP_PATH%

REM Check if the environment activation script exists
if not exist "%ENV_PATH%" (
::    echo Error: Virtual environment activation script not found at %ENV_PATH%
    echo Error: Virtual Environment Not Found. Please contact support for assistance.
    pause
    exit /b
)

REM Check if the application exists
if not exist "%APPDATA_FOLDER%\%APP_NAME%" (
    echo Error: Application Not Found. Please contact support for assistance.
    pause
    exit /b
)

REM Activate the environment
call "%ENV_PATH%"

REM Verify if activation was successful by checking Python version
python --version
if errorlevel 1 (
    echo Error: Failed to activate the Python Environment. Please contact support for assistance.
    pause
    exit /b
)

REM Run the application
cd %APPDATA_FOLDER%
python -m %APP_NAME% --production --open-browser
if errorlevel 1 (
    echo Error: Failed to run the Application. Please contact support for assistance.
    pause
    exit /b
)

pause

@echo off

REM Enable command display for debugging purposes

REM Path to the target application folder
set APPDATA_FOLDER=%APPDATA%\NedAI\NutramateUIAgent

REM Generic path to your Python environment's activation script
set ENV_PATH=%APPDATA_FOLDER%\.venv\Scripts\activate.bat

REM Generic path to your application
set APP_PATH=%APPDATA_FOLDER%\nutramate_ui_agent\main.py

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
if not exist "%APP_PATH%" (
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

REM Run the solara application
python "%APP_PATH%" --production
if errorlevel 1 (
    echo Error: Failed to run the Application. Please contact support for assistance.
    pause
    exit /b
)

pause

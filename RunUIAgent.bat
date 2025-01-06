@echo off

REM Enable command display for debugging purposes

REM Path to the target application folder
set APPDATA_FOLDER=%APPDATA%\NedAI\NutramateUIAgent

REM Generic path to your Python environment's activation script
set ENV_PATH=%APPDATA_FOLDER%\.venv\Scripts\activate.bat

REM Generic path to your Streamlit application
set STREAMLIT_APP_PATH=%APPDATA_FOLDER%\nutramate_ui_agent\ui.py

REM Display paths to confirm they are set correctly
:: echo Activating environment at: %ENV_PATH%
:: echo Running Streamlit application at: %STREAMLIT_APP_PATH%

REM Check if the environment activation script exists
if not exist "%ENV_PATH%" (
::    echo Error: Virtual environment activation script not found at %ENV_PATH%
    echo Error: Virtual Environment Not Found. Please contact support for assistance.
    pause
    exit /b
)

REM Check if the Streamlit application exists
if not exist "%STREAMLIT_APP_PATH%" (
    echo Error: Streamlit Application Not Found. Please contact support for assistance.
    pause
    exit /b
)

REM Activate the environment
call "%ENV_PATH%"

REM Verify if activation was successful by checking Python version
python --version
if errorlevel 1 (
    echo Error: Failed to activate the Python Environment.
    pause
    exit /b
)

REM Run the Streamlit application
streamlit run "%STREAMLIT_APP_PATH%"
if errorlevel 1 (
    echo Error: Failed to run Streamlit Application.
    pause
    exit /b
)

pause

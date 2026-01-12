@echo off
echo Starting Backend...

:: Check if venv exists
if not exist venv (
    echo Virtual environment not found. Creating one...
    python -m venv venv
)

:: Activate venv
call venv\Scripts\activate
if %errorlevel% neq 0 (
    echo Failed to activate venv.
    pause
    exit /b %errorlevel%
)

:: Install dependencies
echo Installing dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Failed to install dependencies.
    pause
    exit /b %errorlevel%
)

:: Run Uvicorn
echo Starting Server on port 8000...
uvicorn main:app --reload --host 0.0.0.0 --port 8000

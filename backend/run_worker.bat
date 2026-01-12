@echo off
echo Starting Celery Worker...

:: Activate venv (Assume it exists, as the backend script handles creation)
if not exist venv (
    echo Virtual environment not found. Please run the backend script first.
    pause
    exit /b 1
)

call venv\Scripts\activate
if %errorlevel% neq 0 (
    echo Failed to activate venv.
    pause
    exit /b %errorlevel%
)

:: Run Celery
celery -A celery_worker.celery_app worker --loglevel=info --pool=solo

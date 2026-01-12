@echo off
echo ========================================
echo Restarting Celery Worker...
echo ========================================
echo.
echo Step 1: Stopping existing Celery workers...
taskkill /F /IM celery.exe 2>nul
if %errorlevel% equ 0 (
    echo Existing workers stopped.
) else (
    echo No existing workers found (this is OK).
)
echo.

echo Step 2: Waiting 2 seconds...
timeout /t 2 /nobreak >nul
echo.

echo Step 3: Starting new Celery worker...
echo.
call run_worker.bat



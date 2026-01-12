@echo off
echo Starting IFM Insight Hub Development Environment...

:: Start Redis (Docker)
start "Redis" cmd /k "if exist redis_bin\redis-server.exe (cd redis_bin && redis-server.exe redis.windows.conf) else (docker-compose up)"

:: Start Backend (FastAPI + Celery)
start "Backend API" cmd /k "cd backend && run_backend.bat"
start "Celery Worker" cmd /k "cd backend && run_worker.bat"

:: Start Frontend (Next.js)
start "Frontend" cmd /k "cd frontend && npm run dev"

echo All services launched!
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo Redis: localhost:6379

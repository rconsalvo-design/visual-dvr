@echo off
echo ========================================
echo   Visual DVR - Development Environment
echo ========================================
echo.
echo   PORTE DEDICATE:
echo   - Database:  5433
echo   - Backend:   8001
echo   - Frontend:  5174
echo.

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

echo [1/3] Starting PostgreSQL with PostGIS on port 5433...
docker-compose up -d db
if errorlevel 1 (
    echo [ERROR] Failed to start database container.
    pause
    exit /b 1
)

echo Waiting for database to be ready...
timeout /t 5 /nobreak >nul

echo [2/3] Starting Backend API on port 8001...
start "Visual DVR - Backend" cmd /k "cd backend && pip install -r requirements.txt && uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload"

echo [3/3] Starting Frontend on port 5174...
start "Visual DVR - Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================
echo   All services starting...
echo ========================================
echo.
echo   Frontend: http://localhost:5174
echo   Backend:  http://localhost:8001
echo   API Docs: http://localhost:8001/docs
echo   Database: localhost:5433
echo.
echo Press any key to open the app in browser...
pause >nul

start http://localhost:5174

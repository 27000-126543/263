@echo off
echo ========================================
echo   Employee Mental Health Monitoring System
echo   One-click Start Script (Windows)
echo ========================================
echo.

echo [1/3] Starting backend server (port 8000)...
cd /d "%~dp0backend"
start "Backend - Port 8000" cmd /k "uvicorn app:app --reload --port 8000"

echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

echo.
echo [2/3] Starting frontend dev server (port 5173)...
cd /d "%~dp0frontend"
start "Frontend - Port 5173" cmd /k "npm run dev"

echo Waiting for frontend to start...
timeout /t 8 /nobreak >nul

echo.
echo [3/3] Opening browser...
start http://localhost:5173

echo.
echo ========================================
echo   Startup complete!
echo   Backend API:  http://localhost:8000/docs
echo   Frontend:     http://localhost:5173
echo   Default account: admin / admin123
echo ========================================
echo.
pause

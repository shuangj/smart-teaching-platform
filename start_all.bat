@echo off
echo 启动智能教学平台...
echo.

echo [1/2] 启动后端服务...
start "Backend" cmd /k "cd /d e:\smart-teaching-platform\backend && python -m uvicorn main:app --host 0.0.0.0 --port 8080"

echo [2/2] 启动前端服务...
cd /d e:\smart-teaching-platform\frontend
start "Frontend" cmd /k "npm run dev"

echo.
echo ========================================
echo   服务启动中，请稍候...
echo.
echo   后端: http://localhost:8080
echo   前端: http://localhost:5173
echo.
echo   启动完成后访问: http://localhost:5173
echo ========================================
echo.
pause

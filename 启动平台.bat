@echo off
chcp 65001 >nul
title 智能教学平台启动器

echo ========================================
echo    考研数学智能教学平台 - 一键启动
echo ========================================
echo.

:: 检查Node.js
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到Node.js，请先安装Node.js
    pause
    exit /b 1
)

:: 检查Python
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到Python，请先安装Python
    pause
    exit /b 1
)

echo [步骤1] 安装前端依赖...
cd /d "%~dp0frontend"
if not exist node_modules (
    call npm install
)
echo.

echo [步骤2] 启动后端服务 (端口8080)...
start "Backend-8080" cmd /k "cd /d "%~dp0backend" && python -m uvicorn main:app --host 0.0.0.0 --port 8080"
echo.

echo [步骤3] 启动前端服务 (端口5173)...
start "Frontend-5173" cmd /k "cd /d "%~dp0frontend" && npm run dev"
echo.

echo ========================================
echo    启动完成！
echo ========================================
echo.
echo    请在浏览器中访问: http://localhost:5173
echo.
echo    智能问答配置:
echo    - 后端API: http://localhost:8080
echo    - 如需配置智谱API Key，调用:
echo      curl -X POST http://localhost:8080/api/config/zhipu-key ^
           -H "Content-Type: application/json" ^
           -d "{\"api_key\":\"您的API Key\"}"
echo.
echo    按任意键打开浏览器...
pause >nul

start http://localhost:5173

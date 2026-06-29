# 智能教学平台启动脚本
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   考研数学智能教学平台 - 启动中" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查并启动后端服务
Write-Host "[1/2] 启动后端服务 (端口8080)..." -ForegroundColor Yellow
$backendJob = Start-Job -ScriptBlock {
    Set-Location -Path "e:\smart-teaching-platform\backend"
    python -m uvicorn main:app --host 0.0.0.0 --port 8080
}

# 等待后端启动
Start-Sleep -Seconds 3

# 检查并启动前端服务
Write-Host "[2/2] 启动前端服务 (端口5173)..." -ForegroundColor Yellow
$frontendJob = Start-Job -ScriptBlock {
    Set-Location -Path "e:\smart-teaching-platform\frontend"
    npm run dev
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "   启动完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "   后端API: http://localhost:8080" -ForegroundColor White
Write-Host "   前端页面: http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "   正在打开浏览器..." -ForegroundColor Cyan
Start-Process "http://localhost:5173"

Write-Host ""
Write-Host "按 Ctrl+C 停止服务" -ForegroundColor Gray

import requests
import json
import time

# 测试配置API Key
api_key = "4880ce0a559a485aa11307998e778024.muajtorMqEbgb8S3"

# 先启动后端
import subprocess
import sys

print("启动后端服务...")
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

# 等待后端启动
time.sleep(5)

try:
    # 设置API Key
    print("\n配置智谱API Key...")
    response = requests.post(
        'http://localhost:9000/api/config/zhipu-key',
        json={"api_key": api_key},
        timeout=10
    )
    print(f"配置结果: {response.status_code} - {response.text}")
    
    # 测试智能问答
    print("\n测试智能问答...")
    response = requests.post(
        'http://localhost:9000/api/ai/chat',
        json={"question": "什么是导数"},
        timeout=30
    )
    print(f"状态: {response.status_code}")
    print(f"响应: {response.text[:500]}...")
    
finally:
    print("\n关闭后端...")
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except:
        proc.kill()

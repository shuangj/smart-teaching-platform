import subprocess
import sys
import time
import requests

# 用uvicorn启动后端
print("用uvicorn启动后端...")
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

print("等待后端启动...")
time.sleep(8)

# 配置智谱API Key
api_key = "4880ce0a559a485aa11307998e778024.muajtorMqEbgb8S3"
print("\n配置智谱API Key...")
try:
    r1 = requests.post('http://localhost:8080/api/config/zhipu-key',
                      json={"api_key": api_key}, timeout=10)
    print(f"配置结果: {r1.status_code} - {r1.text}")
except Exception as e:
    print(f"配置错误: {e}")

# 测试智能问答
print("\n测试智能问答...")
try:
    r2 = requests.post('http://localhost:8080/api/ai/chat',
                     json={"question": "什么是导数"}, timeout=30)
    print(f"Status: {r2.status_code}")
    if r2.status_code == 200:
        data = r2.json()
        answer = data.get('data', {}).get('answer', 'N/A')
        print(f"\n=== 智能问答回答 ===\n{answer}")
except Exception as e:
    print(f"测试错误: {e}")

# 保持运行
print("\n后端已启动，按Ctrl+C停止")
try:
    proc.wait()
except KeyboardInterrupt:
    proc.terminate()

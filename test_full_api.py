import subprocess
import sys
import time
import requests

# 启动后端
print("启动后端服务...")
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    shell=True
)

# 等待启动
print("等待后端启动...")
time.sleep(6)

try:
    # 配置API Key
    api_key = "4880ce0a559a485aa11307998e778024.muajtorMqEbgb8S3"
    print("\n配置智谱API Key...")
    r1 = requests.post('http://localhost:8888/api/config/zhipu-key', 
                       json={"api_key": api_key}, timeout=10)
    print(f"配置结果: {r1.status_code} - {r1.text}")
    
    # 测试问答
    print("\n测试智能问答...")
    r2 = requests.post('http://localhost:8888/api/ai/chat',
                       json={"question": "什么是导数"}, timeout=30)
    print(f"状态: {r2.status_code}")
    if r2.status_code == 200:
        data = r2.json()
        print(f"\n回答:\n{data.get('data', {}).get('answer', 'N/A')[:300]}...")
    else:
        print(f"错误: {r2.text}")
        
except Exception as e:
    print(f"错误: {e}")
finally:
    print("\n关闭后端...")
    proc.terminate()

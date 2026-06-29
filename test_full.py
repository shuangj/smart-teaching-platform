import requests
import json
import sys
import time
import subprocess
import signal

# 先启动后端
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
    # 测试API
    print("\n测试智能问答API...")
    response = requests.post(
        'http://localhost:9001/api/ai/chat',
        json={"question": "导数"},
        timeout=10
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n答案: {data.get('data', {}).get('answer', 'N/A')}")
finally:
    # 关闭后端
    print("\n关闭后端...")
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except:
        proc.kill()

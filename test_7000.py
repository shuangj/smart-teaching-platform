import subprocess
import sys
import time
import requests

# 尝试用uvicorn在7000端口启动
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7000"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

print("等待...")
time.sleep(8)

# 测试API
try:
    r = requests.post('http://localhost:7000/api/ai/chat', json={"question": "导数"}, timeout=15)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"回答: {data['data']['answer'][:200]}...")
    else:
        print(f"Response: {r.text}")
except Exception as e:
    print(f"Error: {e}")

proc.terminate()

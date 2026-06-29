import subprocess
import sys
import time

# 启动后端
print("启动后端...")
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

# 等待
time.sleep(8)

# 测试
import requests
try:
    r = requests.post('http://localhost:5000/api/ai/chat',
                     json={"question": "导数"}, timeout=15)
    print(f"\nStatus: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"回答: {data['data']['answer'][:200]}...")
except Exception as e:
    print(f"Error: {e}")

# 关闭
proc.terminate()
print("\n后端已关闭")

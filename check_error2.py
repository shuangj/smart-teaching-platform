import subprocess
import sys
import time

# 尝试用uvicorn直接启动
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5001"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

print("等待...")
time.sleep(8)

# 测试API
import requests
try:
    r = requests.post('http://localhost:5001/api/ai/chat', json={"question": "导数"}, timeout=10)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        print(f"Response: {r.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

# 关闭
proc.terminate()
try:
    out, _ = proc.communicate(timeout=2)
    print("Output:", out[:1000])
except:
    pass

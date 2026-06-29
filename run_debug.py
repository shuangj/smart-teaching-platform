import subprocess
import sys
import time
import requests

# 启动后端并实时输出
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

print("等待后端启动...")
time.sleep(6)

# 测试
try:
    r = requests.post('http://localhost:5000/api/ai/chat',
                    json={"question": "导数"}, timeout=15)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.text[:500]}")
except Exception as e:
    print(f"Error: {e}")

# 获取后端输出
print("\n--- 后端日志 ---")
proc.terminate()
out, _ = proc.communicate()
print(out[:2000])

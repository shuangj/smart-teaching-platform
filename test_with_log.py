import subprocess
import sys
import time
import requests

# 启动后端
print("启动后端...")
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1
)

print("等待后端启动...")
time.sleep(8)

# 测试所有API
tests = [
    ("GET", "/", None),
    ("GET", "/openapi.json", None),
    ("POST", "/api/ai/chat", {"question": "导数"}),
]

for method, path, json_data in tests:
    try:
        if method == "GET":
            r = requests.get(f'http://localhost:8080{path}', timeout=10)
        else:
            r = requests.post(f'http://localhost:8080{path}', json=json_data, timeout=10)
        print(f"{method} {path}: {r.status_code}")
    except Exception as e:
        print(f"{method} {path}: Error - {e}")

# 获取后端日志
print("\n--- 后端日志 ---")
proc.terminate()
time.sleep(1)
out, _ = proc.communicate()
print(out[-1500:])

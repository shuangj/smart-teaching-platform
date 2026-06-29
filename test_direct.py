import subprocess
import sys
import time
import requests
import urllib3
urllib3.disable_warnings()

# 启动后端
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

print("等待后端启动...")
time.sleep(6)

# 先测试根路径
try:
    r = requests.get('http://localhost:5000/', timeout=10, verify=False)
    print(f"GET / : {r.status_code}")
except Exception as e:
    print(f"GET / Error: {e}")

# 测试openapi
try:
    r = requests.get('http://localhost:5000/openapi.json', timeout=10, verify=False)
    print(f"GET /openapi.json : {r.status_code}")
    if r.status_code == 200:
        import json
        data = json.loads(r.text)
        paths = list(data.get('paths', {}).keys())
        print(f"API paths: {paths[:10]}...")
except Exception as e:
    print(f"GET /openapi.json Error: {e}")

# 测试ai/chat
try:
    r = requests.post('http://localhost:5000/api/ai/chat',
                    json={"question": "导数"}, timeout=15, verify=False)
    print(f"POST /api/ai/chat : {r.status_code}")
    if r.status_code == 200:
        print(f"Response: {r.text[:200]}")
except Exception as e:
    print(f"POST /api/ai/chat Error: {e}")

proc.terminate()

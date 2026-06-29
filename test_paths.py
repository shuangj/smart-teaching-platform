import subprocess
import sys
import time
import requests

# 启动后端
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

time.sleep(6)

# 获取openapi
r = requests.get('http://localhost:5000/openapi.json', timeout=10)
import json
data = json.loads(r.text)
paths = data.get('paths', {})
print("所有API路径:")
for path in sorted(paths.keys()):
    methods = list(paths[path].keys())
    print(f"  {path}: {methods}")

proc.terminate()

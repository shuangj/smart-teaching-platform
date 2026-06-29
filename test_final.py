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
    text=True
)

print("等待后端启动...")
time.sleep(8)

# 测试智能问答
print("\n测试智能问答...")
try:
    r = requests.post('http://localhost:8080/api/ai/chat',
                     json={"question": "什么是导数"}, timeout=30)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        answer = data.get('data', {}).get('answer', 'N/A')
        print(f"\n=== 智能问答回答 ===\n{answer[:500]}...")
except Exception as e:
    print(f"Error: {e}")

proc.terminate()
print("\n测试完成")

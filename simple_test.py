import subprocess
import sys
import time

# 先杀掉占用8080端口的进程
print("检查8080端口...")
result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
for line in result.stdout.split('\n'):
    if ':8080' in line and 'LISTENING' in line:
        parts = line.split()
        if len(parts) >= 5:
            pid = parts[-1]
            print(f"结束进程 {pid}...")
            subprocess.run(['taskkill', '/F', '/PID', pid])

# 等待
time.sleep(2)

# 启动后端
print("\n启动后端...")
backend = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
)

# 等待启动
time.sleep(6)

# 测试
print("测试API...")
import requests
try:
    r = requests.post('http://localhost:8080/api/ai/chat', json={"question": "导数"}, timeout=10)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        print("智能问答正常工作!")
        print(f"回答: {r.json()['data']['answer'][:100]}...")
except Exception as e:
    print(f"Error: {e}")

print("\n按回车键关闭后端...")
input()
backend.terminate()

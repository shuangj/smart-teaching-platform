import subprocess
import sys

# 先清理旧进程
print("检查端口...")
result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
for line in result.stdout.split('\n'):
    if ':8888' in line and 'LISTENING' in line:
        pid = line.split()[-1]
        print(f"结束旧进程 {pid}...")
        subprocess.run(['taskkill', '/F', '/PID', pid])

# 启动后端
print("启动后端...")
proc = subprocess.Popen(
    [sys.executable, "main.py"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
)
print(f"后端已启动, PID: {proc.pid}")
print("按Ctrl+C停止")
proc.wait()

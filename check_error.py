import subprocess
import sys

# 尝试用uvicorn直接启动
proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5001"],
    cwd="e:/smart-teaching-platform/backend",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

import time
time.sleep(6)

# 获取输出
out, _ = proc.communicate(timeout=1)
print("Output:", out[:2000] if out else "No output")

proc.terminate()

import uvicorn
import sys
sys.path.insert(0, 'e:/smart-teaching-platform/backend')

# 导入应用
from main import app

if __name__ == "__main__":
    print("启动后端服务在端口 18000...")
    uvicorn.run(app, host="0.0.0.0", port=18000, log_level="info")

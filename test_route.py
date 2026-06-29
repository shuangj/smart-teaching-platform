import sys
sys.path.insert(0, 'e:/smart-teaching-platform/backend')
import main

# 列出所有路由
print("所有路由:")
for route in main.app.routes:
    if hasattr(route, 'methods') and hasattr(route, 'path'):
        print(f"  {route.methods} {route.path}")

# 快速测试
import sys
sys.path.insert(0, 'e:/smart-teaching-platform/backend')

# 直接测试AI问答函数
from main import ai_chat

result = ai_chat({"question": "导数是什么"})
print("Status: OK")
print(f"Answer: {result['data']['answer'][:200]}...")

import requests

# 测试前端
try:
    r1 = requests.get('http://localhost:5173', timeout=3)
    print(f"前端 5173: {r1.status_code}")
except Exception as e:
    print(f"前端 5173: 失败")

# 测试后端API (通过代理)
try:
    r2 = requests.post('http://localhost:5173/api/ai/chat',
                       json={"question": "导数"}, timeout=10)
    print(f"API (通过代理): {r2.status_code}")
    if r2.status_code == 200:
        print(f"回答: {r2.json()['data']['answer'][:100]}...")
except Exception as e:
    print(f"API: 失败 - {e}")

# 直接测试后端
try:
    r3 = requests.post('http://localhost:5174/api/ai/chat',
                       json={"question": "导数"}, timeout=10)
    print(f"后端直连 5174: {r3.status_code}")
except Exception as e:
    print(f"后端直连 5174: 失败 - {str(e)[:50]}")

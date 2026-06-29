import requests

# 通过前端代理测试
try:
    r = requests.post('http://localhost:5173/api/ai/chat',
                     json={"question": "什么是导数"}, timeout=15)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        print(f"回答: {r.json()['data']['answer'][:150]}...")
except Exception as e:
    print(f"Error: {e}")

import requests
try:
    # 测试智能问答
    r = requests.post('http://localhost:3000/api/ai/chat', 
                     json={"question": "什么是导数"}, timeout=10)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"Answer: {data.get('data', {}).get('answer', 'N/A')[:150]}...")
except Exception as e:
    print(f"Error: {e}")

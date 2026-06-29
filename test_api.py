import requests

# 测试各个端口
ports = [8080, 8888, 9000]
for port in ports:
    try:
        r = requests.post(f'http://localhost:{port}/api/ai/chat',
                         json={"question": "导数"}, timeout=10)
        print(f"端口 {port}: {r.status_code}")
        if r.status_code == 200:
            print(f"回答: {r.json()['data']['answer'][:100]}...")
            break
    except Exception as e:
        print(f"端口 {port}: 连接失败")

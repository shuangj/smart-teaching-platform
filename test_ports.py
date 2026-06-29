import requests
ports = [3000, 5173, 8000, 9000, 9001, 8888]
for port in ports:
    try:
        r = requests.post(f'http://localhost:{port}/api/ai/chat', 
                        json={"question": "test"}, timeout=3)
        print(f"Port {port}: {r.status_code}")
    except Exception as e:
        print(f"Port {port}: {e}")

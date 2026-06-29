import requests
ports = [3000, 5173, 8000]
for port in ports:
    try:
        r = requests.get(f'http://localhost:{port}', timeout=2)
        print(f"Port {port}: {r.status_code}")
    except Exception as e:
        print(f"Port {port}: 无法连接 - {str(e)[:50]}")

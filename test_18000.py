import requests
try:
    r = requests.post('http://localhost:18000/api/ai/chat', 
                    json={"question": "导数"}, timeout=10)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.text[:300]}")
except Exception as e:
    print(f"Error: {e}")

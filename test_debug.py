import requests
try:
    r = requests.post('http://localhost:3000/api/ai/chat', 
                     json={"question": "导数"}, timeout=10)
    print(f"Status: {r.status_code}")
    print(f"Response: {r.text}")
except Exception as e:
    print(f"Error: {e}")

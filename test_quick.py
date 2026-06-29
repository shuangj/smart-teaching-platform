import requests
r = requests.post('http://localhost:8080/api/ai/chat', json={'question': '求导 x^2'})
print(r.text)

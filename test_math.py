import requests

# 测试求导问题
r = requests.post('http://localhost:8080/api/ai/chat', json={'question': '求导 x^2+3x+1'})
print("状态码:", r.status_code)
print("响应:", r.text[:500] if r.text else "空响应")

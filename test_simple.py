import requests

# 测试一个简单的问题
r = requests.post('http://localhost:8080/api/ai/chat', json={'question': '导数是什么'})
print("状态码:", r.status_code)
print("响应:", r.text[:1000] if r.text else "空响应")

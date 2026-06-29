import requests

# 测试智能问答
r = requests.post('http://localhost:8080/api/ai/chat', json={'question': '导数是什么'})
print("智能问答测试:")
print("状态码:", r.status_code)
print("响应:", r.text[:500] if r.text else "空响应")

import requests
# 设置智谱API Key
r = requests.post('http://localhost:8080/api/config/zhipu-key', json={'api_key': '4880ce0a559a485aa11307998e778024.muajtorMqEbgb8S3'})
print("设置API Key:", r.json())

# 测试智能问答
r2 = requests.post('http://localhost:8080/api/ai/chat', json={'question': '求导：f(x)=x^2+3x+1'})
print("\n智能问答测试:")
print(r2.json())

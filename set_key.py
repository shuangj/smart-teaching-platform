import requests

# 配置智谱API Key
api_key = "4880ce0a559a485aa11307998e778024.muajtorMqEbgb8S3"
r = requests.post('http://localhost:8080/api/config/zhipu-key',
                 json={"api_key": api_key}, timeout=10)
print(f"配置结果: {r.text}")

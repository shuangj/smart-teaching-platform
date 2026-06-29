import socket

ports = [3000, 5000, 5173, 8000, 8080, 8888, 9000, 9999]
for port in ports:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = s.connect_ex(('127.0.0.1', port))
    if result == 0:
        print(f"端口 {port}: 已开放")
    s.close()

print("\n检查完成")

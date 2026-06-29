import socket
s = socket.socket()
s.settimeout(2)
r = s.connect_ex(('localhost', 7687))
print('connected' if r == 0 else 'not connected')
s.close()

import socket

# 服务器的公网 IP 和端口
HOST = 'frp.fancybag.cn'  # 在这里替换为服务器的公网 IP 地址
PORT = 20125            # 与服务器相同的端口

# 创建一个 TCP/IP 套接字
client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# 连接到服务器
client_socket.connect((HOST, PORT))
print(f"连接到服务器 {HOST}:{PORT}")

# 发送数据
message = "你好，服务器！"
client_socket.sendall(message.encode())

# 接收服务器的响应
data = client_socket.recv(1024)
print(f"收到服务器响应: {data.decode()}")

# 关闭连接
client_socket.close()

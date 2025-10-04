import socket

# 服务器配置
HOST = '0.0.0.0'  # 监听所有可用的网络接口
PORT = 5000       # 监听端口

# 创建一个 TCP/IP 套接字
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.bind((HOST, PORT))

# 开始监听连接
server_socket.listen(1)
print(f"服务器正在监听 {HOST}:{PORT}...")

# 等待客户端连接
conn, addr = server_socket.accept()
print(f"连接来自 {addr}")

# 接收并发送数据
while True:
    data = conn.recv(1024)
    if not data:
        break
    print(f"接收到消息: {data.decode()}")
    response = f"服务器收到消息: {data.decode()}"
    conn.sendall(response.encode())

# 关闭连接
conn.close()
server_socket.close()

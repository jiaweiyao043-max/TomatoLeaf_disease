import socket
import time
import av
import struct
from io import BytesIO
import cv2
import tomatoleaf_detect
BUFFER_SIZE = 1048576  # 1MB缓冲区
fps = 10
HOST = "0.0.0.0"  # 监听所有可用接口
PORT = 8880
detector = tomatoleaf_detect.YOLODetector('best.pt')
# 创建TCP套接字并绑定
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.bind((HOST, PORT))
server_socket.listen(1)
print(f"服务器正在{HOST}:{PORT}监听...")

# 等待客户端连接
client_socket, client_address = server_socket.accept()
print(f"客户端{client_address}已连接")

# 创建H265解码上下文（启用硬件加速）
codec = av.CodecContext.create('hevc', 'r')

try:
    while True:
        buffer = BytesIO()
        try:
            while True:
                # 接收帧头
                header = b''
                while len(header) < 8:
                    chunk = client_socket.recv(8 - len(header))
                    if not chunk:
                        break
                    header += chunk
                if len(header) < 8:
                    break
                total_size, nalu_count = struct.unpack("<LL", header)

                # 接收帧数据
                received = 0
                buffer = BytesIO()
                while received < total_size:
                    chunk_size = min(BUFFER_SIZE, total_size - received)
                    chunk = client_socket.recv(chunk_size)
                    if not chunk:
                        break
                    buffer.write(chunk)
                    received += len(chunk)

                # 分割NAL单元并解码
                buffer.seek(0)
                raw_data = buffer.getvalue()
                pos = 0

                # 根据MCU发送的nalu_count分割数据
                for _ in range(nalu_count):
                    # 假设每个NALU前有4字节长度头
                    nalu_size = struct.unpack("<L", raw_data[pos:pos + 4])[0]
                    pos += 4
                    nalu_data = raw_data[pos:pos + nalu_size]
                    pos += nalu_size

                    # 构造AVPacket进行解码
                    packet = av.packet.Packet(nalu_data)
                    try:
                        frames = codec.decode(packet)
                        for frame in frames:
                            if isinstance(frame, av.VideoFrame):
                                img = frame.to_ndarray(format='bgr24')
                                results = detector.detect_image(img)
                                cv2.imshow('H265 Stream', results)
                                if cv2.waitKey(1) == 27:  # ESC键退出
                                    raise KeyboardInterrupt
                    except Exception as e:
                        print(f"解码错误: {e}")

                buffer = BytesIO()  # 重置缓冲区

        except (ConnectionResetError, KeyboardInterrupt):
            print("连接断开")
            break

finally:
    # 清理资源
    client_socket.close()
    server_socket.close()
    cv2.destroyAllWindows()
    print("服务器已关闭")
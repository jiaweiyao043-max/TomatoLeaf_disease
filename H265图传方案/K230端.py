from libs.PipeLine import PipeLine, ScopedTiming
import os, sys, gc, time, socket, _thread, ustruct, struct
from media.sensor import Sensor
from media.media import MediaManager
import ulab.numpy as np
import network
from media.display import *
from media.vencoder import *
from media.sensor import *
from media.media import *
from machine import FPIOA, UART
import uctypes

# 服务端IP和端口
SERVER_IP = "192.168.137.1"
SERVER_PORT = 8880

SSID = "7581"  # 热点名
PASSWORD = "1234567890"  # 热点密码

# 固定IP配置
#FIXED_IP = "192.168.1.4"      # 固定IP地址
#GATEWAY = "192.168.1.1"        # 网关地址
#NETMASK = "255.255.255.0"      # 子网掩码
#DNS = "192.168.1.1"            # DNS服务器

def sta_test():
    """连接指定Wi-Fi热点"""
    sta = network.WLAN(network.STA_IF)
    if not sta.active():
        sta.active(True)
    print("WiFi模块激活状态:", sta.active())
    print("初始连接状态:", sta.status())

    # 扫描WIFI
    wifi_list = sta.scan()
    for wifi in wifi_list:
        ssid = wifi.ssid
        rssi = wifi.rssi
        print(f"SSID:{ssid}, 信号强度:{rssi}dBm")

    # 设置固定IP（在连接之前设置）
#    print(f"\n设置固定IP: {FIXED_IP}")
#    sta.ifconfig((FIXED_IP, NETMASK, GATEWAY, DNS))

    # 连接指定WIFI
    print(f"正在连接: {SSID}...")
    sta.connect(SSID, PASSWORD)

    max_wait = 10
    while max_wait > 0:
        if sta.isconnected():
            break
        max_wait -= 1
        time.sleep(1)
        print(f"等待连接，剩余次数: {max_wait}")
#    if sta.isconnected():
#        ip_info = sta.ifconfig()
#        print("\nWiFi连接成功！")
#        print(f"IP地址: {ip_info[0]}")
#        print(f"子网掩码: {ip_info[1]}")
#        print(f"网关: {ip_info[2]}")
#        print(f"DNS服务器: {ip_info[3]}")
#        if ip_info[0] == FIXED_IP:
#            print("✅ 固定IP生效")
#        else:
#            print(f"⚠️ 固定IP失败，当前IP: {ip_info[0]}")
#    else:
#        print("连接失败，请检查密码或信号强度")

sta_test()


class K230_Camera_Client:
    """K230相机客户端"""
    def __init__(self, server_addr=(SERVER_IP, SERVER_PORT)):
        self.server_addr = server_addr
        self.resolution = (640, 480)
        self.sensor_init()
        self.H265_init()
        self.socket_init()
        MediaManager.init()
        self.sensor.run()
        self.h265_initialized = False

    def sensor_init(self):
        self.sensor = Sensor(id=2)
        self.sensor.reset()
        self.sensor.set_hmirror(False)
        self.sensor.set_vflip(False)
        # 配置通道
        self.sensor.set_framesize(Sensor.VGA, chn=CAM_CHN_ID_0)
        self.sensor.set_pixformat(Sensor.YUV420SP, chn=CAM_CHN_ID_0)
        self.sensor.set_framesize(Sensor.VGA, chn=CAM_CHN_ID_1)
        self.sensor.set_pixformat(Sensor.RGB888, chn=CAM_CHN_ID_1)
        self.link = MediaManager.link(
            self.sensor.bind_info(chn=CAM_CHN_ID_0)['src'],
            (VIDEO_ENCODE_MOD_ID, VENC_DEV_ID, VENC_CHN_ID_0)
        )

    def H265_init(self):
        self.encoder = Encoder()
        self.streamData = StreamData()
        self.encoder.SetOutBufs(chn=VENC_CHN_ID_0, buf_num=8, width=640, height=480)
        self.chnAttr = ChnAttrStr(
            self.encoder.PAYLOAD_TYPE_H265,
            self.encoder.H265_PROFILE_MAIN,
            640,
            480
        )

    def H265_Start(self):
        if not self.h265_initialized:
            self.encoder.Create(VENC_CHN_ID_0, self.chnAttr)
            self.encoder.Start(VENC_CHN_ID_0)
            self.h265_initialized = True
            print("H265编码器已启动")

    def H265_deint(self):
        if self.h265_initialized:
            self.encoder.Stop(VENC_CHN_ID_0)
            self.encoder.Destroy(VENC_CHN_ID_0)
            self.h265_initialized = False
            print("H265编码器已停止")

    def socket_init(self):
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client_socket.setblocking(False)  # 非阻塞
        print(f"准备连接到服务端: {self.server_addr}")

    def connect_server(self):
        max_retries = 5
        for attempt in range(max_retries):
            try:
                self.client_socket.connect(self.server_addr)
                print(f"成功连接到服务端: {self.server_addr}")
                return True
            except OSError as e:
                if e.args[0] not in (115,  EINPROGRESS := 115):  # EINPROGRESS, 非阻塞连接中
                    print(f"连接失败({attempt+1}/{max_retries}): {e}")
                    time.sleep(2)
        print("达到最大重试次数，连接失败")
        return False

    def H265_send_frame(self, client):
        """发送H265帧（非阻塞安全 + 分块）"""
        self.encoder.GetStream(VENC_CHN_ID_0, self.streamData)

        total_size = sum(4 + self.streamData.data_size[i] for i in range(self.streamData.pack_cnt))
        nalu_count = self.streamData.pack_cnt
        header = ustruct.pack("<LL", total_size, nalu_count)

        # 构建数据缓冲
        data_buffer = bytearray()
        for i in range(nalu_count):
            nalu_size = self.streamData.data_size[i]
            data_buffer += ustruct.pack("<L", nalu_size)
            nalu_data = uctypes.bytearray_at(self.streamData.data[i], nalu_size)
            data_buffer.extend(nalu_data)

        # 发送头
        total_sent = 0
        while total_sent < len(header):
            try:
                sent = client.send(header[total_sent:])
                if sent == 0:
                    raise RuntimeError("连接中断")
                total_sent += sent
            except OSError as e:
                if e.args[0] == 11:  # EAGAIN
                    time.sleep(0.005)
                else:
                    raise

        # 分块发送数据
        CHUNK_SIZE = 8192
        total_sent = 0
        while total_sent < len(data_buffer):
            try:
                end = min(total_sent + CHUNK_SIZE, len(data_buffer))
                sent = client.send(data_buffer[total_sent:end])
                if sent == 0:
                    raise RuntimeError("连接中断")
                total_sent += sent
            except OSError as e:
                if e.args[0] == 11:  # EAGAIN
                    time.sleep(0.005)
                else:
                    raise

        self.encoder.ReleaseStream(VENC_CHN_ID_0, self.streamData)
        return True

    def H265_Transform(self, client):
        """单次H265编码发送"""
        self.H265_Start()
        try:
            self.H265_send_frame(client)
        except Exception as e:
            print(f"发送数据异常: {e}")

    def run(self):
        """客户端主循环"""
        try:
            if not self.connect_server():
                return
            print("开始发送H265视频流...")

            while True:
                try:
                    self.H265_Transform(self.client_socket)
                except OSError as e:
                    print(f"发送失败: {e}, 尝试重新连接...")
                    self.client_socket.close()
                    self.socket_init()
                    if not self.connect_server():
                        print("重连失败，等待5秒再试")
                        time.sleep(5)
        except KeyboardInterrupt:
            print("用户中断，程序退出")
        finally:
            self.H265_deint()
            self.sensor.stop()
            MediaManager.deinit()
            if hasattr(self, 'client_socket'):
                self.client_socket.close()
            print("客户端已关闭")


if __name__ == "__main__":
    client = K230_Camera_Client()
    client.run()

# esp32_remote_car_tk.py
import tkinter as tk
from tkinter import ttk, messagebox
import socket
import threading
import time
import json
import os


class ESP32RemoteCar:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("ESP32遥控车控制器")
        self.window.geometry("600x450")

        # ESP32连接参数
        self.esp32_ip = tk.StringVar(value="192.168.31.187")
        self.esp32_port = tk.IntVar(value=8888)
        self.connected = False
        self.sock = None

        # 控制参数
        self.current_cmd = None
        self.send_interval = 0.1  # 发送间隔（秒）
        self.last_send_time = 0
        self.send_thread = None
        self.running = False

        # 状态变量
        self.status_text = tk.StringVar(value="准备连接...")
        self.log_messages = []

        # 创建界面
        self.create_widgets()

        # 加载设置
        self.load_settings()

        # 绑定键盘事件
        self.setup_keyboard_bindings()

    def create_widgets(self):
        """创建界面组件"""
        # 连接控制区域
        self.create_connection_frame()

        # 控制面板区域
        self.create_control_panel()

        # 状态显示区域
        self.create_status_frame()

        # 日志区域
        self.create_log_frame()

    def create_connection_frame(self):
        """创建连接控制区域"""
        frame = ttk.LabelFrame(self.window, text="连接设置", padding=10)
        frame.grid(row=0, column=0, columnspan=2, padx=10, pady=5, sticky="ew")

        # IP地址
        ttk.Label(frame, text="ESP32 IP地址:").grid(row=0, column=0, sticky="w")
        ip_entry = ttk.Entry(frame, textvariable=self.esp32_ip, width=20)
        ip_entry.grid(row=0, column=1, padx=5)

        # 端口
        ttk.Label(frame, text="端口:").grid(row=0, column=2, padx=(20, 5))
        port_entry = ttk.Entry(frame, textvariable=self.esp32_port, width=8)
        port_entry.grid(row=0, column=3)

        # 连接/断开按钮
        self.connect_btn = ttk.Button(frame, text="连接", command=self.toggle_connection, width=10)
        self.connect_btn.grid(row=0, column=4, padx=(20, 5))

        # 测试连接按钮
        test_btn = ttk.Button(frame, text="测试", command=self.test_connection, width=8)
        test_btn.grid(row=0, column=5)

        # 状态指示灯
        self.status_led = tk.Canvas(frame, width=20, height=20)
        self.status_led.grid(row=0, column=6, padx=10)
        self.draw_led("red")

        # 状态标签
        self.status_label = ttk.Label(frame, textvariable=self.status_text)
        self.status_label.grid(row=1, column=0, columnspan=7, pady=(10, 0), sticky="w")

    def create_control_panel(self):
        """创建控制面板"""
        frame = ttk.LabelFrame(self.window, text="方向控制", padding=15)
        frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

        # 设置网格权重
        for i in range(3):
            frame.grid_rowconfigure(i, weight=1)
            frame.grid_columnconfigure(i, weight=1)

        # 按钮样式
        btn_style = {"width": 10, "height": 3, "font": ("Arial", 12, "bold")}

        # 前进按钮
        self.btn_forward = tk.Button(frame, text="前进\n(W)",
                                     bg="lightblue",
                                     command=lambda: self.start_command('w'),
                                     **btn_style)
        self.btn_forward.grid(row=0, column=1, padx=5, pady=5, sticky="nsew")

        # 左转按钮
        self.btn_left = tk.Button(frame, text="左转\n(A)",
                                  bg="lightblue",
                                  command=lambda: self.start_command('a'),
                                  **btn_style)
        self.btn_left.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")

        # 停止按钮
        self.btn_stop = tk.Button(frame, text="停止\n(空格)",
                                  bg="orange",
                                  command=lambda: self.start_command(' '),
                                  **btn_style)
        self.btn_stop.grid(row=1, column=1, padx=5, pady=5, sticky="nsew")

        # 右转按钮
        self.btn_right = tk.Button(frame, text="右转\n(D)",
                                   bg="lightblue",
                                   command=lambda: self.start_command('d'),
                                   **btn_style)
        self.btn_right.grid(row=1, column=2, padx=5, pady=5, sticky="nsew")

        # 后退按钮
        self.btn_backward = tk.Button(frame, text="后退\n(S)",
                                      bg="lightblue",
                                      command=lambda: self.start_command('s'),
                                      **btn_style)
        self.btn_backward.grid(row=2, column=1, padx=5, pady=5, sticky="nsew")

        # 绑定按钮事件（按下和释放）
        self.bind_button_events()

    def create_status_frame(self):
        """创建状态显示区域"""
        frame = ttk.LabelFrame(self.window, text="状态信息", padding=10)
        frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")

        # 速度控制
        ttk.Label(frame, text="发送频率:").grid(row=0, column=0, sticky="w", pady=5)
        self.speed_var = tk.DoubleVar(value=10.0)  # Hz
        speed_scale = ttk.Scale(frame, from_=1, to=50, variable=self.speed_var,
                                command=lambda v: self.update_speed(v))
        speed_scale.grid(row=0, column=1, padx=5, sticky="ew")

        self.speed_label = ttk.Label(frame, text="10 Hz")
        self.speed_label.grid(row=0, column=2, padx=5)

        # 当前指令显示
        ttk.Label(frame, text="当前指令:").grid(row=1, column=0, sticky="w", pady=5)
        self.current_cmd_label = ttk.Label(frame, text="无", font=("Arial", 16, "bold"))
        self.current_cmd_label.grid(row=1, column=1, columnspan=2, sticky="w", padx=5)

        # 发送统计
        ttk.Label(frame, text="发送统计:").grid(row=2, column=0, sticky="w", pady=5)
        self.send_count_var = tk.IntVar(value=0)
        ttk.Label(frame, textvariable=self.send_count_var).grid(row=2, column=1, sticky="w")
        ttk.Label(frame, text="次").grid(row=2, column=2, sticky="w")

        # 连接时间
        ttk.Label(frame, text="连接时间:").grid(row=3, column=0, sticky="w", pady=5)
        self.uptime_var = tk.StringVar(value="00:00:00")
        ttk.Label(frame, textvariable=self.uptime_var).grid(row=3, column=1, columnspan=2, sticky="w")

    def create_log_frame(self):
        """创建日志区域"""
        frame = ttk.LabelFrame(self.window, text="操作日志", padding=10)
        frame.grid(row=2, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")

        # 日志文本框
        self.log_text = tk.Text(frame, height=6, width=70)
        self.log_text.grid(row=0, column=0, sticky="nsew")

        # 滚动条
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=scrollbar.set)

        # 清空日志按钮
        clear_btn = ttk.Button(frame, text="清空日志", command=self.clear_log, width=10)
        clear_btn.grid(row=1, column=0, pady=(5, 0), sticky="w")

    def bind_button_events(self):
        """绑定按钮的按下和释放事件"""
        buttons = [
            (self.btn_forward, 'w'),
            (self.btn_backward, 's'),
            (self.btn_left, 'a'),
            (self.btn_right, 'd'),
            (self.btn_stop, ' ')
        ]

        for button, key in buttons:
            button.bind('<ButtonPress-1>', lambda e, k=key: self.start_command(k))
            button.bind('<ButtonRelease-1>', lambda e, k=key: self.stop_command())

    def setup_keyboard_bindings(self):
        """绑定键盘事件"""
        self.window.bind('<KeyPress>', self.on_key_press)
        self.window.bind('<KeyRelease>', self.on_key_release)
        self.window.bind('<FocusIn>', lambda e: self.window.focus_set())

        # 绑定窗口关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

    def draw_led(self, color):
        """绘制状态指示灯"""
        self.status_led.delete("all")
        self.status_led.create_oval(2, 2, 18, 18, fill=color, outline="black", width=1)

    def log_message(self, message):
        """记录日志消息"""
        timestamp = time.strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"

        self.log_messages.append(full_message)
        if len(self.log_messages) > 50:  # 限制日志数量
            self.log_messages.pop(0)

        # 更新显示
        self.log_text.delete(1.0, tk.END)
        for msg in self.log_messages:
            self.log_text.insert(tk.END, msg + "\n")

        # 自动滚动到底部
        self.log_text.see(tk.END)

    def clear_log(self):
        """清空日志"""
        self.log_messages.clear()
        self.log_text.delete(1.0, tk.END)

    def update_speed(self, value):
        """更新发送频率"""
        speed = float(value)
        self.send_interval = 1.0 / speed
        self.speed_label.config(text=f"{speed:.1f} Hz")
        self.log_message(f"发送频率调整为 {speed:.1f} Hz")

    def toggle_connection(self):
        """连接/断开ESP32"""
        if not self.connected:
            self.connect()
        else:
            self.disconnect()

    def connect(self):
        """连接到ESP32"""
        ip = self.esp32_ip.get()
        port = self.esp32_port.get()

        if not ip:
            messagebox.showerror("错误", "请输入ESP32的IP地址")
            return

        try:
            self.log_message(f"正在连接到 {ip}:{port}...")

            # 创建socket连接
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(3)
            self.sock.connect((ip, port))
            self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # 禁用Nagle算法
            self.sock.settimeout(0.1)  # 接收超时100ms

            self.connected = True
            self.connect_btn.config(text="断开")
            self.draw_led("green")
            self.status_text.set(f"已连接到 {ip}")

            # 启动发送线程
            self.running = True
            self.send_thread = threading.Thread(target=self.send_loop, daemon=True)
            self.send_thread.start()

            # 启动连接时间计时
            self.connection_start_time = time.time()
            self.update_uptime()

            self.log_message("✅ 连接成功!")

            # 发送初始测试命令
            threading.Thread(target=self.send_test_command, daemon=True).start()

        except socket.timeout:
            messagebox.showerror("连接超时", f"无法连接到 {ip}:{port}\n请检查网络和ESP32")
            self.status_text.set("连接超时")
            self.draw_led("red")
        except ConnectionRefusedError:
            messagebox.showerror("连接被拒绝", "ESP32服务器未启动或端口错误")
            self.status_text.set("连接被拒绝")
            self.draw_led("red")
        except Exception as e:
            messagebox.showerror("连接错误", f"连接失败: {str(e)}")
            self.status_text.set(f"错误: {str(e)}")
            self.draw_led("red")

    def disconnect(self):
        """断开连接"""
        self.running = False
        self.connected = False

        if self.sock:
            try:
                self.sock.close()
            except:
                pass
            self.sock = None

        self.connect_btn.config(text="连接")
        self.draw_led("red")
        self.status_text.set("已断开连接")
        self.current_cmd_label.config(text="无")

        self.log_message("🔌 连接已断开")

    def send_test_command(self):
        """发送测试命令"""
        if self.connected:
            time.sleep(0.5)
            self.send_raw_command(' ')  # 发送停止命令测试

    def send_raw_command(self, command):
        """发送原始命令到ESP32"""
        if not self.connected or not self.sock:
            return False

        try:
            self.sock.send(command.encode())
            return True
        except Exception as e:
            self.log_message(f"❌ 发送失败: {str(e)}")
            self.disconnect()
            return False

    def send_loop(self):
        """发送循环（在单独线程中运行）"""
        send_count = 0

        while self.running and self.connected:
            current_time = time.time()

            # 检查是否需要发送命令
            if self.current_cmd and (current_time - self.last_send_time) >= self.send_interval:
                if self.send_raw_command(self.current_cmd):
                    self.last_send_time = current_time
                    send_count += 1

                    # 更新UI（在主线程中执行）
                    if send_count % 10 == 0:  # 每10次更新一次显示
                        self.window.after(0, lambda: self.send_count_var.set(send_count))

            time.sleep(0.01)  # 避免过高CPU占用

        # 线程结束时清理
        self.window.after(0, lambda: self.send_count_var.set(send_count))

    def start_command(self, command):
        """开始发送命令"""
        if not self.connected:
            self.log_message("⚠️ 请先连接到ESP32")
            return

        self.current_cmd = command
        self.update_command_display()

        # 立即发送一次命令
        if self.send_raw_command(command):
            self.last_send_time = time.time()

    def stop_command(self):
        """停止发送命令"""
        if self.current_cmd and self.current_cmd != ' ':
            # 发送停止命令
            if self.connected:
                self.send_raw_command(' ')
            self.current_cmd = None
            self.update_command_display()

    def update_command_display(self):
        """更新命令显示"""
        if self.current_cmd:
            cmd_text = {
                'w': "前进",
                's': "后退",
                'a': "左转",
                'd': "右转",
                ' ': "停止"
            }.get(self.current_cmd, self.current_cmd)

            self.current_cmd_label.config(text=cmd_text)
            self.log_message(f"执行: {cmd_text}")
        else:
            self.current_cmd_label.config(text="无")

    def on_key_press(self, event):
        """键盘按下事件"""
        key = event.keysym.lower()
        key_map = {
            'w': 'w', 'up': 'w',
            's': 's', 'down': 's',
            'a': 'a', 'left': 'a',
            'd': 'd', 'right': 'd',
            'space': ' '
        }

        if key in key_map:
            command = key_map[key]
            self.start_command(command)

            # 高亮对应按钮
            self.highlight_button(command, True)

    def on_key_release(self, event):
        """键盘释放事件"""
        key = event.keysym.lower()
        key_map = {
            'w': 'w', 'up': 'w',
            's': 's', 'down': 's',
            'a': 'a', 'left': 'a',
            'd': 'd', 'right': 'd',
            'space': ' '
        }

        if key in key_map:
            command = key_map[key]
            self.stop_command()
            self.highlight_button(command, False)

    def highlight_button(self, command, pressed):
        """高亮显示按钮"""
        button_map = {
            'w': self.btn_forward,
            's': self.btn_backward,
            'a': self.btn_left,
            'd': self.btn_right,
            ' ': self.btn_stop
        }

        if command in button_map:
            button = button_map[command]
            if pressed:
                button.config(bg="yellow", relief="sunken")
            else:
                button.config(bg="lightblue", relief="raised")

    def test_connection(self):
        """测试连接"""
        if self.connected:
            messagebox.showinfo("测试", "已经连接到ESP32")
        else:
            ip = self.esp32_ip.get()
            port = self.esp32_port.get()

            try:
                test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                test_sock.settimeout(2)
                test_sock.connect((ip, port))
                test_sock.close()
                messagebox.showinfo("测试", f"可以连接到 {ip}:{port}")
            except Exception as e:
                messagebox.showerror("测试失败", f"无法连接到 {ip}:{port}\n错误: {str(e)}")

    def update_uptime(self):
        """更新连接时间"""
        if self.connected:
            elapsed = time.time() - self.connection_start_time
            hours = int(elapsed // 3600)
            minutes = int((elapsed % 3600) // 60)
            seconds = int(elapsed % 60)
            self.uptime_var.set(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

            # 每秒更新一次
            self.window.after(1000, self.update_uptime)

    def load_settings(self):
        """加载保存的设置"""
        try:
            if os.path.exists("esp32_settings.json"):
                with open("esp32_settings.json", "r") as f:
                    settings = json.load(f)
                    self.esp32_ip.set(settings.get("ip", "192.168.29.138"))
                    self.esp32_port.set(settings.get("port", 8888))
        except:
            pass

    def save_settings(self):
        """保存设置"""
        try:
            settings = {
                "ip": self.esp32_ip.get(),
                "port": self.esp32_port.get()
            }
            with open("esp32_settings.json", "w") as f:
                json.dump(settings, f)
        except:
            pass

    def on_closing(self):
        """窗口关闭事件"""
        self.save_settings()
        self.running = False
        self.disconnect()

        if self.send_thread and self.send_thread.is_alive():
            self.send_thread.join(timeout=1)

        self.window.destroy()

    def run(self):
        """运行程序"""
        # 配置网格权重
        self.window.grid_rowconfigure(1, weight=1)
        self.window.grid_columnconfigure(0, weight=1)
        self.window.grid_columnconfigure(1, weight=1)

        # 运行主循环
        self.window.mainloop()


if __name__ == "__main__":
    app = ESP32RemoteCar()
    app.run()
# 基于 YOLOv8 的番茄叶部病害巡检车系统

> Tomato Leaf Disease Inspection Vehicle System Based on YOLOv8

一个面向温室环境的智能农业机器人系统，集成 YOLOv8 深度学习病害检测、ESP32 视频流传输和 STM32 小车运动控制，实现对番茄叶部病害的实时远程巡检。

## 系统架构

```
ESP32 (巡检车上)                  PC (地面站)                     STM32F1 (巡检车上)
┌─────────────────┐    H.265      ┌──────────────────┐    TCP/WiFi    ┌─────────────────┐
│ 摄像头采集       │ ──────────→  │ 视频流解码        │              │ 接收UART指令     │
│ H.265编码        │   TCP:6001   │ YOLOv8病害检测    │ ──────────→  │ 电机驱动         │
│ TCP Server:8888  │ ←────────── │ Tkinter控制GUI    │   TCP:8888   │ 超声波避障       │
│ 控制指令转发      │   WASD命令   │ OpenCV实时显示    │              │ 红外循迹         │
└─────────────────┘              └──────────────────┘              └─────────────────┘
```

- **ESP32**：采集摄像头画面并进行 H.265 编码，通过 TCP 将视频流发送至 PC，同时接收控制指令并通过 UART 转发给 STM32
- **PC**：接收并解码视频流，运行 YOLOv8 模型进行番茄叶部病害实时检测，提供 Tkinter 图形界面用于小车远程控制
- **STM32F1**：接收指令驱动电机/舵机，搭载超声波避障和红外循迹功能

## 目录结构

```
TomatoLeaf_disease/           # PC 端 Python 应用
├── tomatoleaf_detect.py      # YOLODetector 类：图像/视频推理封装
├── H265服务端（PC）.py        # 主服务端：接收视频流 + YOLO 检测显示
├── train_yolov8s.py          # YOLOv8s 训练启动脚本
├── best.pt                   # 微调后的 YOLOv8s 权重 (6.2 MB)
├── yolov8s.pt                # YOLOv8s 预训练权重 (22.5 MB)
├── datasets/                 # 数据集（YOLO 格式，gitignore）
├── esp32/
│   ├── esp32_wifi.py         # Tkinter 控制 GUI (WASD + 速度调节)
│   └── esp32_settings.json   # 默认网络配置 (192.168.137.3:8888)
├── models/                   # 训练检查点
└── runs/                     # 训练输出 (gitignore)

小车端/                        # STM32F1 固件（Keil MDK 项目）
    └── STM32小车总代码/
        └── User/
            ├── main.c        # 主循环：UART 指令解析与电机控制
            └── mycontrol.c   # 超声波避障 + 红外循迹
```

## 功能特性

- **实时病害检测**：基于 YOLOv8s，支持 7 种番茄叶部病害的实时分类与定位
- **H.265 视频传输**：ESP32 硬件编码 + PC PyAV 软解码，带宽效率高
- **远程小车控制**：Tkinter 图形界面，通过 WASD 键盘控制小车行进、速度、照明
- **自动驾驶能力**：STM32 端集成超声波避障和红外循迹
- **灵活部署**：视频接收、病害检测、小车控制各模块可独立运行

## 检测类别

| 类别 | 英文名称 |
|------|----------|
| 细菌性斑点病 | Bacterial Spot |
| 早疫病 | Early Blight |
| 健康 | Healthy |
| 晚疫病 | Late Blight |
| 叶霉病 | Leaf Mold |
| 靶斑病 | Target Spot |
| 黑斑病 | black spot |

## 环境依赖

```bash
pip install ultralytics opencv-python av numpy
```

- Python 3.8+
- [ultralytics](https://github.com/ultralytics/ultralytics) (YOLOv8)
- opencv-python (图像显示与处理)
- av (PyAV, H.265 解码)
- numpy

## 快速开始

### 1. 训练模型

```bash
cd TomatoLeaf_disease
python train_yolov8s.py
```

训练配置：YOLOv8s，输入尺寸 640×640，100 轮，batch=4，GPU 加速，早停 patience=20。

也可使用预训练权重直接推理：

```bash
python tomatoleaf_detect.py   # 修改 main 部分指定图片/视频路径
```

### 2. 启动 PC 端检测服务

```bash
cd TomatoLeaf_disease
python H265服务端（PC）.py
```

服务端监听 `0.0.0.0:8880`，等待 ESP32 连接后开始接收视频流并进行实时检测。

或使用集成入口（监听 :6001，使用 DataReceiver 协议）：

```bash
python toolx2.py
```

### 3. 启动小车控制界面

```bash
cd TomatoLeaf_disease/esp32
python esp32_wifi.py
```

默认连接 `192.168.137.3:8888`，可通过 `esp32_settings.json` 修改目标地址。

### 4. 部署小车端固件

使用 Keil uVision5 打开 `小车端/.../Project.uvprojx`，编译并烧录至 STM32F1。

## 数据集

来源于 [Roboflow](https://universe.roboflow.com/sylhet-agricultural-university/tomato-leaf-diseases-detect/dataset/3)（Sylhet Agricultural University, Public Domain），YOLO 标注格式，包含训练集、验证集和测试集。

## 硬件组成

- **ESP32-CAM**：摄像头采集 + WiFi 传输 + H.265 编码
- **STM32F103**：电机驱动、舵机控制、传感器采集
- **超声波传感器** (HC-SR04)：障碍物检测
- **红外传感器**：循迹导航
- **PC**：运行 YOLOv8 推理和控制 GUI

## 通信协议

| 链路 | 协议 | 端口 | 方向 |
|------|------|------|------|
| ESP32 → PC | TCP (H.265 视频流) | 6001 / 8880 | 视频上传 |
| PC → ESP32 | TCP (WASD 指令) | 8888 | 远程控制 |
| ESP32 → STM32 | UART (115200bps) | — | 指令转发 |

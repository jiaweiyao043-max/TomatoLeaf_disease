import cv2
from lib.h265 import VideoStreamHandler
from lib.receiver import DataReceiver
import tomatoleaf_detect
# 创建视频处理器和接收器
video_handler = VideoStreamHandler()
receiver = DataReceiver(video_handler)
detector = tomatoleaf_detect.YOLODetector('best.pt')
# 创建OpenCV窗口
cv2.namedWindow('H265 Stream', cv2.WINDOW_NORMAL)
cv2.resizeWindow('H265 Stream', 800, 600)

# 启动接收器
receiver.start()

# 主循环
try:
    while True:
        # 获取视频帧
        frame = video_handler.get_frame()

        if frame is not None:
            # 显示原始图像
            results = detector.detect_image(frame)
            cv2.imshow('H265 Stream', results)
            # cv2.imshow('H265 Stream', results)

        # 按ESC键退出
        key = cv2.waitKey(10) & 0xFF
        if key == 27:  # ESC键
            break

finally:
    receiver.stop()
    cv2.destroyAllWindows()
    print("Application exited")
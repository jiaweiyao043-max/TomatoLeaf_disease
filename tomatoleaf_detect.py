import cv2
from ultralytics import YOLO
import numpy as np


class YOLODetector:
    def __init__(self, model_path):
        self.model = YOLO(model_path)
        self.class_names = self.model.names  # 获取类别名称

    def detect_image(self, image_frame, conf_threshold=0.25):
        """检测单张图片"""
        # 读取图片
        # img = cv2.imread(image_path)

        # 进行预测
        results = self.model(image_frame, conf=conf_threshold)[0]

        # 绘制检测框
        annotated_img = self.plot_boxes(image_frame, results)

        # 显示结果
        # cv2.imshow('Detection Result', annotated_img)

        # 保存结果
        # cv2.imwrite('detected_image.jpg', annotated_img)

        return annotated_img

    def detect_video(self, video_path, output_path='output.mp4'):
        """检测视频"""
        cap = cv2.VideoCapture(video_path)

        # 获取视频属性
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = int(cap.get(cv2.CAP_PROP_FPS))

        # 创建VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # 检测
            results = self.model(frame)[0]

            # 绘制框
            frame_with_boxes = self.plot_boxes(frame, results)

            # 写入输出视频
            out.write(frame_with_boxes)

            # 实时显示（可选）
            cv2.imshow('Video Detection', frame_with_boxes)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        out.release()
        cv2.destroyAllWindows()

    def plot_boxes(self, image, results):
        """在图像上绘制检测框"""
        img = image.copy()

        # 遍历所有检测结果
        for box in results.boxes:
            # 获取坐标
            x1, y1, x2, y2 = map(int, box.xyxy[0])

            # 获取置信度和类别
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            label = f"{self.class_names[cls_id]}: {conf:.2f}"

            # 绘制矩形框
            cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)

            # 绘制标签背景
            (text_width, text_height), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2
            )
            cv2.rectangle(
                img,
                (x1, y1 - text_height - baseline - 5),
                (x1 + text_width, y1),
                (0, 255, 0),
                -1
            )

            # 绘制标签文字
            cv2.putText(
                img, label, (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2
            )

        return img


# 使用示例
# if __name__ == "__main__":
    # 初始化检测器
    # detector = YOLODetector('best.pt')

    # 检测图片
    # results = detector.detect_image(frame)

    # 或者检测视频
    # detector.detect_video('input.mp4', 'output.mp4')
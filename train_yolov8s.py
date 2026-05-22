from ultralytics import YOLO

# 指定数据集路径
model = YOLO('yolov8s.pt')
results = model.train(
    data='D:\\桌面\\毕设\\TomatoLeaf_disease\\tomatodataset\\data.yaml',
    imgsz=640,
    device=[0,],
    epochs=100,
    workers=0,
    batch=4,
    patience=20
)
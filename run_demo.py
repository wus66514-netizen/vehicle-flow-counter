"""原开源项目（ultralytics YOLOv8）的最小示例：验证环境已跑通。

用法:
    python run_demo.py --source 0                  # 摄像头实时检测
    python run_demo.py --source path/to/image.jpg  # 检测单张图片
    python run_demo.py --source path/to/video.mp4  # 检测视频

这是原项目的标准用法，仅用于证明"环境配置成功、原项目可运行"；
功能扩展见 app.py（跨线计数系统）。
"""
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import argparse
import cv2
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", default="models/yolov8n.pt")
    parser.add_argument("--source", default="0", help="0=摄像头, 或图片/视频路径")
    parser.add_argument("--conf", type=float, default=0.25)
    args = parser.parse_args()

    model = YOLO(args.weights)
    print(f"[run_demo] 模型加载成功: {args.weights}")

    if args.source.isdigit():
        cap = cv2.VideoCapture(int(args.source))
        print("[run_demo] 打开摄像头，按 q 退出")
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            results = model.predict(frame, conf=args.conf, verbose=False)
            cv2.imshow("YOLOv8 demo (original)", results[0].plot())
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        cap.release()
        cv2.destroyAllWindows()
    else:
        results = model.predict(args.source, conf=args.conf, verbose=False, save=True)
        print(f"[run_demo] 检测完成，结果保存在: {results[0].save_dir}")


if __name__ == "__main__":
    main()

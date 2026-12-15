"""基于 YOLOv8 + ByteTrack 的跨线目标计数系统（主程序）。

这是在原开源项目 ultralytics 基础上的功能扩展：在原项目"目标检测"能力之上，
自主实现了虚拟计数线、穿越方向判断、去抖冷却、实时统计面板、轨迹可视化、
结果视频与 CSV 日志输出等功能。

用法示例:
    # 车辆计数（默认 car/bus/truck），摄像头实时
    python app.py --source 0

    # 对交通视频计数，只统计 car 和 truck，结果存到 output/
    python app.py --source data/traffic.mp4 --classes 2,7

    # 人流计数
    python app.py --source data/people.mp4 --classes 0

    # 自定义计数线坐标（x1,y1,x2,y2）
    python app.py --source data/traffic.mp4 --line 100,360,1180,360
"""
import os
# 避免 Anaconda 环境下 numpy/torch/opencv 各自的 OpenMP 运行时冲突
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import argparse
import time

import cv2

from counter.detector import Detector, parse_classes
from counter.line_counter import LineCounter
from counter.visualizer import Visualizer
from counter.utils import CsvLogger


def parse_line(line_str, w, h):
    """解析计数线，没指定就默认画在画面中间的横线。"""
    if line_str:
        coords = [int(v) for v in line_str.split(",")]
        return (coords[0], coords[1]), (coords[2], coords[3])
    return (int(w * 0.15), h // 2), (int(w * 0.85), h // 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0", help="0=摄像头, 或视频/图片路径")
    ap.add_argument("--weights", default="models/yolov8n.pt")
    ap.add_argument("--classes", default="2,5,7",
                    help="统计的类别 id 或名字，逗号分隔；默认 2,5,7(car,bus,truck)")
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--line", default=None, help="计数线 x1,y1,x2,y2，默认画面中间横线")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--output", default="output/result.mp4")
    ap.add_argument("--csv", default="output/count_log.csv")
    ap.add_argument("--max-frames", type=int, default=0, help="只处理前 N 帧，0=不限制")
    ap.add_argument("--no-show", action="store_true", help="不弹窗显示（仅写文件）")
    args = ap.parse_args()

    classes = parse_classes(args.classes)
    detector = Detector(args.weights, conf=args.conf, classes=classes, imgsz=args.imgsz)
    print(f"[app] 模型就绪: {args.weights}, 统计类别={args.classes}")

    src = int(args.source) if args.source.isdigit() else args.source
    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开输入源: {args.source}")
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_in = cap.get(cv2.CAP_PROP_FPS) or 25.0
    print(f"[app] 输入尺寸 {w}x{h}, 帧率 {fps_in:.1f}")

    p1, p2 = parse_line(args.line, w, h)
    counter = LineCounter(p1, p2)
    visualizer = Visualizer(counter)
    logger = CsvLogger(args.csv)

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(args.output, fourcc, fps_in, (w, h))

    frame_idx = 0
    t_prev = time.time()
    fps_smooth = 0.0
    show = not args.no_show

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame_idx += 1

            detections = detector.track(frame)
            events = counter.update(detections, frame_idx=frame_idx)
            for e in events:
                logger.log(e)
                print(f"  [count] frame={frame_idx} #{e['track_id']} "
                      f"{e['name']} -> {e['direction']} | in={counter.counts_in} "
                      f"out={counter.counts_out} total={counter.total}")

            now = time.time()
            dt = now - t_prev
            t_prev = now
            inst_fps = 1.0 / dt if dt > 0 else 0
            fps_smooth = inst_fps if fps_smooth == 0 else fps_smooth * 0.9 + inst_fps * 0.1

            vis = visualizer.draw(frame, detections, fps=fps_smooth, frame_idx=frame_idx)
            writer.write(vis)

            if show:
                cv2.imshow("YOLOv8 Line Counting", vis)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            if args.max_frames and frame_idx >= args.max_frames:
                break
    finally:
        cap.release()
        writer.release()
        logger.close()
        if show:
            cv2.destroyAllWindows()

    print(f"\n[app] 完成: 共处理 {frame_idx} 帧")
    print(f"[app] 最终计数 -> IN={counter.counts_in}  OUT={counter.counts_out}  "
          f"TOTAL={counter.total}")
    print(f"[app] 输出视频: {os.path.abspath(args.output)}")
    print(f"[app] 计数日志: {os.path.abspath(args.csv)}")


if __name__ == "__main__":
    main()

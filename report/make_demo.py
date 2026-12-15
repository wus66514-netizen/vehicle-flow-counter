"""生成用于交付的轻量演示视频（720p，便于入库与在线预览）。"""
import os

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "demo")
os.makedirs(OUT, exist_ok=True)

JOBS = [
    ("output/traffic_result.mp4", "demo/traffic_demo.mp4", 640, 360, 2),
    ("output/result.mp4", "demo/people_demo.mp4", 512, 384, 1),
]


def convert(src, dst, w, h, step=1):
    cap = cv2.VideoCapture(os.path.join(ROOT, src))
    fps = (cap.get(cv2.CAP_PROP_FPS) or 25) / step
    sw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    sh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    vw = cv2.VideoWriter(os.path.join(ROOT, dst), cv2.VideoWriter_fourcc(*"mp4v"),
                         fps, (w, h))
    n = idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            if (sw, sh) != (w, h):
                frame = cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA)
            vw.write(frame)
            n += 1
        idx += 1
    cap.release()
    vw.release()
    size = os.path.getsize(os.path.join(ROOT, dst)) / 1024 / 1024
    print(f"{dst}: {n} 帧 {w}x{h} {fps:.0f}fps {size:.1f} MB")


if __name__ == "__main__":
    for job in JOBS:
        convert(*job)

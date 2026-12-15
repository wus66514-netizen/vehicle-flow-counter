"""可视化：在帧上叠加检测框、轨迹、计数线与统计面板。"""
import cv2
import numpy as np

# 每个类别一个颜色（BGR）
CLASS_COLORS = {
    "person": (0, 255, 0), "car": (255, 200, 0), "truck": (0, 140, 255),
    "bus": (255, 0, 200), "motorcycle": (0, 255, 255), "bicycle": (200, 200, 0),
}
DEFAULT_COLOR = (180, 180, 180)


class Visualizer:
    def __init__(self, counter, line_color=(0, 255, 0)):
        self.counter = counter
        self.line_color = line_color

    def draw(self, frame, detections, fps=0.0, frame_idx=0):
        # 画计数线
        p1 = tuple(self.counter.p1.astype(int))
        p2 = tuple(self.counter.p2.astype(int))
        cv2.line(frame, p1, p2, self.line_color, 3)
        cv2.circle(frame, p1, 6, (0, 0, 255), -1)
        cv2.circle(frame, p2, 6, (0, 0, 255), -1)
        # 线两侧标注 in / out 方向
        mid = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
        cv2.putText(frame, "COUNT LINE", (mid[0] - 60, mid[1] - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.line_color, 2)

        for det in detections:
            color = CLASS_COLORS.get(det["name"], DEFAULT_COLOR)
            x1, y1, x2, y2 = [int(v) for v in det["bbox"]]
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            label = f"{det['name']} #{det['track_id']} {det['conf']:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
            cv2.putText(frame, label, (x1 + 2, y1 - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
            # 画中心点
            cv2.circle(frame, (int(det["cx"]), int(det["cy"])), 3, (0, 0, 255), -1)
            # 画最近轨迹
            tid = det["track_id"]
            if tid in self.counter.tracks:
                hist = self.counter.tracks[tid]["history"]
                for i in range(1, len(hist)):
                    a = (int(hist[i - 1][0]), int(hist[i - 1][1]))
                    b = (int(hist[i][0]), int(hist[i][1]))
                    cv2.line(frame, a, b, color, 2)

        # 左上角统计面板（半透明背景）
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (280, 150), (30, 30, 30), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        cv2.putText(frame, f"IN  (->): {self.counter.counts_in}", (22, 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(frame, f"OUT (<-): {self.counter.counts_out}", (22, 74),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
        cv2.putText(frame, f"TOTAL  : {self.counter.total}", (22, 106),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(frame, f"FPS:{fps:5.1f}  frame:{frame_idx}", (22, 138),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)
        return frame

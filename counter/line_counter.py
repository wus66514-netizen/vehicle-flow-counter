"""跨线计数核心算法（本项目自主实现的功能扩展）。

思路：
1. 在画面中画一条虚拟计数线（线段 AB）。
2. 对每个被跟踪的目标，用叉积判断它的中心点落在线的哪一侧。
3. 当某目标从上一帧的一侧变到另一侧时，判定为"穿越计数线"。
4. 穿越瞬间，用目标最近的位移向量在线的法向上的投影正负，区分方向（in / out）。
5. 穿越后给该目标加冷却帧数，防止它在线附近抖动时被反复计数；冷却结束后允许再次计数（支持往返场景）。
"""
import numpy as np
from collections import OrderedDict


class LineCounter:
    def __init__(self, p1, p2, cooldown=25):
        self.p1 = np.array(p1, dtype=float)
        self.p2 = np.array(p2, dtype=float)
        self.cooldown = cooldown
        self.counts_in = 0
        self.counts_out = 0
        # 每个 track 的状态：history 中心点轨迹、last_side 上一帧侧别、
        # cooldown 剩余冷却、counted 本周期是否已计数
        self.tracks = OrderedDict()
        # 最近一次计数事件，供外部记录日志
        self.last_event = None
        self._max_history = 40
        self._max_idle = 60  # 超过这么多帧没出现的 track 会被清理

    @staticmethod
    def _cross(p, a, b):
        """叉积：>0 表示 p 在直线 ab 的一侧，<0 在另一侧，=0 在线上。"""
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

    def _side(self, p):
        c = self._cross(p, self.p1, self.p2)
        if c > 0:
            return 1
        if c < 0:
            return -1
        return 0

    def update(self, detections, frame_idx=None):
        """更新一帧的检测结果，返回这一帧新产生的计数事件列表。

        Returns:
            list[dict]: [{track_id, name, direction, cx, cy, frame}]
        """
        events = []
        seen_ids = set()
        for det in detections:
            tid = det["track_id"]
            seen_ids.add(tid)
            if tid not in self.tracks:
                self.tracks[tid] = {
                    "history": [],
                    "last_side": None,
                    "cooldown": 0,
                    "counted": False,
                    "idle": 0,
                }
            t = self.tracks[tid]
            t["idle"] = 0
            side = self._side((det["cx"], det["cy"]))
            # 正好落在线上（侧别为0）时不判断穿越，避免边界抖动
            if side != 0 and t["last_side"] is not None and t["last_side"] != side and not t["counted"]:
                # 发生穿越：用最近一段位移判断方向
                if len(t["history"]) >= 1:
                    prev = np.array(t["history"][-1], dtype=float)
                    cur = np.array([det["cx"], det["cy"]], dtype=float)
                    move = cur - prev
                    line_dir = self.p2 - self.p1
                    normal = np.array([-line_dir[1], line_dir[0]])  # 线的一个法向
                    direction = "in" if np.dot(move, normal) > 0 else "out"
                    if direction == "in":
                        self.counts_in += 1
                    else:
                        self.counts_out += 1
                    event = {
                        "track_id": tid,
                        "name": det["name"],
                        "direction": direction,
                        "cx": det["cx"],
                        "cy": det["cy"],
                        "frame": frame_idx,
                    }
                    events.append(event)
                    self.last_event = event
                    t["counted"] = True
                    t["cooldown"] = self.cooldown
            if side != 0:
                t["last_side"] = side
            t["history"].append((det["cx"], det["cy"]))
            if len(t["history"]) > self._max_history:
                t["history"].pop(0)
            if t["cooldown"] > 0:
                t["cooldown"] -= 1
                if t["cooldown"] == 0:
                    t["counted"] = False  # 冷却结束，允许该目标再次被计数
        # 清理长期消失的 track，避免内存无限增长
        for tid in list(self.tracks.keys()):
            if tid not in seen_ids:
                self.tracks[tid]["idle"] += 1
                if self.tracks[tid]["idle"] > self._max_idle:
                    del self.tracks[tid]
        return events

    @property
    def total(self):
        return self.counts_in + self.counts_out

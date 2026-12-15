"""YOLOv8 检测器封装：提供检测与多目标跟踪（ByteTrack）能力。

这部分是对原开源项目 ultralytics 的直接调用，属于"跑通原项目"的基础能力；
在此之上，line_counter / visualizer 才是本项目自主实现的功能扩展。
"""
import numpy as np
from ultralytics import YOLO

# COCO 80 类中常用的类别 id（便于命令行按名字筛选）
COCO_NAMES = {
    0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 4: "airplane",
    5: "bus", 6: "train", 7: "truck", 8: "boat", 9: "traffic light",
    10: "fire hydrant", 11: "stop sign", 12: "parking meter", 13: "bench",
}


def parse_classes(classes_str):
    """把 '2,5,7' 或 'car,bus,truck' 解析成类别 id 列表。"""
    if not classes_str:
        return None
    ids = []
    for token in classes_str.split(","):
        token = token.strip()
        if not token:
            continue
        if token.isdigit():
            ids.append(int(token))
        else:
            for cid, name in COCO_NAMES.items():
                if name == token:
                    ids.append(cid)
                    break
    return ids if ids else None


class Detector:
    def __init__(self, weights, device="cpu", conf=0.35, classes=None, imgsz=640):
        self.model = YOLO(weights)
        self.device = device
        self.conf = conf
        self.classes = classes
        self.imgsz = imgsz
        self.names = self.model.names  # {id: name}

    def track(self, frame):
        """对一帧做跟踪推理，返回统一格式的检测列表。

        Returns:
            list[dict]: 每个元素含 track_id / cls / conf / bbox / cx / cy / name
        """
        results = self.model.track(
            frame,
            persist=True,          # 跨帧保持 track id
            verbose=False,
            conf=self.conf,
            device=self.device,
            classes=self.classes,
            imgsz=self.imgsz,
            tracker="bytetrack.yaml",
        )
        dets = []
        r = results[0]
        if r.boxes is None or len(r.boxes) == 0:
            return dets
        ids = r.boxes.id
        xyxy = r.boxes.xyxy.cpu().numpy()
        confs = r.boxes.conf.cpu().numpy()
        clss = r.boxes.cls.cpu().numpy().astype(int)
        for i in range(len(xyxy)):
            # 没有分配到 track id 的目标跳过（计数必须依赖稳定 id）
            tid = int(ids[i].item()) if ids is not None else -1
            if tid < 0:
                continue
            x1, y1, x2, y2 = xyxy[i].tolist()
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0
            cls_id = int(clss[i])
            dets.append({
                "track_id": tid,
                "cls": cls_id,
                "name": self.names.get(cls_id, str(cls_id)),
                "conf": float(confs[i]),
                "bbox": (x1, y1, x2, y2),
                "cx": cx,
                "cy": cy,
            })
        return dets

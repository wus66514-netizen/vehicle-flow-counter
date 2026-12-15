"""计数日志：把每次穿越事件写入 CSV，便于后续统计分析。"""
import csv
import os
from datetime import datetime


class CsvLogger:
    def __init__(self, csv_path):
        self.csv_path = csv_path
        os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
        self._file = open(csv_path, "w", newline="", encoding="utf-8-sig")
        self._writer = csv.writer(self._file)
        self._writer.writerow(["timestamp", "frame", "track_id", "class", "direction", "x", "y"])

    def log(self, event):
        self._writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            event.get("frame", ""),
            event["track_id"],
            event["name"],
            event["direction"],
            round(event["cx"], 1),
            round(event["cy"], 1),
        ])
        self._file.flush()

    def close(self):
        self._file.close()

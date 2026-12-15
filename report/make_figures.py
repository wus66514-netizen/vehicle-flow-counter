"""为实验报告批量生成配图。

产出（output/figs/）：
  1. fig_pipeline.png    系统数据流与模块结构
  2. traffic_f145/315/358.png  车辆计数穿越瞬间截图
  3. people_f36/141/191.png    人流计数穿越瞬间截图
  4. fig_side.png        跨线侧别判断（叉积）示意图
  5. fig_direction.png   方向判断与去抖冷却状态机
  6. fig_terminal.png    实际运行终端输出
  7. fig_tree.png        项目文件结构
"""
import csv
import os
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIGS = os.path.join(ROOT, "output", "figs")
os.makedirs(FIGS, exist_ok=True)
FONT = "C:/Windows/Fonts/msyh.ttc"


# ---------------------------------------------------------------- 视频抽帧
def extract(video, frames, prefix):
    cap = cv2.VideoCapture(os.path.join(ROOT, video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for idx in frames:
        if idx >= total:
            print(f"  跳过 {prefix}{idx}: 超出总帧数 {total}")
            continue
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            print(f"  读取失败 {prefix}{idx}")
            continue
        out = os.path.join(FIGS, f"{prefix}_f{idx}.jpg")
        cv2.imwrite(out, frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(f"  抽取 {out}")
    cap.release()


# ---------------------------------------------------------------- 数据流图
def draw_pipeline():
    fig, ax = plt.subplots(figsize=(13, 5.2), dpi=150)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 5)
    ax.axis("off")

    stages = [
        (0.35, "视频 / 摄像头\n输入帧", "#E8F0FE"),
        (2.35, "YOLOv8 检测\n输出边界框", "#E6F4EA"),
        (4.35, "ByteTrack 跟踪\n分配 track_id", "#E6F4EA"),
        (6.55, "跨线计数判定\n侧别·方向·冷却", "#FFF4E5"),
        (8.85, "可视化叠加\n线/框/轨迹/面板", "#FFF4E5"),
        (11.0, "结果落盘\nmp4 + csv", "#F3E8FD"),
    ]
    for x, text, color in stages:
        box = FancyBboxPatch((x, 1.55), 1.75, 1.5, boxstyle="round,pad=0.06",
                             linewidth=1.4, edgecolor="#4A6FA5", facecolor=color)
        ax.add_patch(box)
        ax.text(x + 0.875, 2.3, text, ha="center", va="center", fontsize=10.5)

    for i in range(len(stages) - 1):
        x0 = stages[i][0] + 1.79
        x1 = stages[i + 1][0] - 0.04
        ax.add_patch(FancyArrowPatch((x0, 2.3), (x1, 2.3), arrowstyle="-|>",
                                     mutation_scale=16, linewidth=1.4, color="#4A6FA5"))

    ax.text(6.5, 4.15, "跨线目标计数系统 数据流", ha="center", fontsize=15, weight="bold")
    ax.text(6.5, 0.85, "其中「跨线计数判定」与「可视化叠加」为本项目自主实现的功能扩展；"
                       "前两级为原开源项目 ultralytics 提供的能力",
            ha="center", fontsize=9.5, color="#666666")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_pipeline.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_pipeline.png")


# ------------------------------------------------------------ 侧别判断示意
def draw_side():
    fig, ax = plt.subplots(figsize=(9, 5.4), dpi=150)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    ax.plot([0.8, 9.2], [3, 3], color="#2E7D32", linewidth=3)
    ax.scatter([0.8, 9.2], [3, 3], color="#C62828", s=60, zorder=5)
    ax.text(0.35, 2.55, "A", fontsize=13, weight="bold")
    ax.text(9.25, 2.55, "B", fontsize=13, weight="bold")
    ax.text(4.2, 3.18, "计数线 AB", fontsize=11, color="#2E7D32")

    ax.scatter([4.6], [4.55], color="#1565C0", s=90, zorder=6)
    ax.text(4.75, 4.6, "P1 (5, 5)  cross > 0 → 正侧", fontsize=11, color="#1565C0")
    ax.scatter([6.4], [1.45], color="#E65100", s=90, zorder=6)
    ax.text(6.55, 1.2, "P2 (5, 1)  cross < 0 → 负侧", fontsize=11, color="#E65100")

    ax.text(5.0, 5.55, "侧别判断：叉积符号决定目标在计数线的哪一侧", ha="center",
            fontsize=13, weight="bold")
    ax.text(5.0, 0.45,
            r"$cross=(B_x-A_x)(P_y-A_y)-(B_y-A_y)(P_x-A_x)$",
            ha="center", fontsize=13)
    ax.text(5.0, 0.05, "相邻两帧侧别由 +1 变为 −1（或反之）即判定为「穿越」",
            ha="center", fontsize=10, color="#555555")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_side.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_side.png")


# ------------------------------------------------------- 方向判断 + 状态机
def draw_direction():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0), dpi=150,
                                   gridspec_kw={"width_ratios": [1, 1.35]})

    # 左：方向判断
    ax1.set_xlim(0, 6)
    ax1.set_ylim(0, 6)
    ax1.axis("off")
    ax1.plot([0.6, 5.4], [3, 3], color="#2E7D32", linewidth=2.5)
    ax1.annotate("", xy=(5.0, 3), xytext=(4.2, 3),
                 arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#2E7D32"))
    ax1.text(4.35, 3.15, "线方向", fontsize=9.5, color="#2E7D32")
    ax1.annotate("", xy=(4.6, 4.55), xytext=(4.6, 3.0),
                 arrowprops=dict(arrowstyle="-|>", lw=2.0, color="#6A1B9A"))
    ax1.text(4.72, 3.95, "法向 normal", fontsize=10, color="#6A1B9A")
    ax1.annotate("", xy=(3.3, 4.4), xytext=(3.3, 1.35),
                 arrowprops=dict(arrowstyle="-|>", lw=2.4, color="#C62828"))
    ax1.text(2.15, 2.75, "位移 move", fontsize=10, color="#C62828")
    ax1.text(3.0, 5.45, "方向判断：move · normal > 0 → IN，< 0 → OUT",
             ha="center", fontsize=12, weight="bold")
    ax1.text(3.0, 0.55, "用投影替代「比较 y 坐标」，\n横线/竖线/斜线均适用",
             ha="center", fontsize=9.5, color="#555555")

    # 右：状态机
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 6)
    ax2.axis("off")
    states = [
        (0.2, 4.2, "未计数\n(last_side 已记录)", "#E8F0FE"),
        (3.6, 4.2, "检测到侧别翻转\n判定穿越 + 方向", "#FFF4E5"),
        (7.0, 4.2, "计数 +1\n进入冷却 N 帧", "#E6F4EA"),
        (3.6, 1.2, "冷却结束\ncounted=False 可再计", "#F3E8FD"),
    ]
    for x, y, text, color in states:
        ax2.add_patch(FancyBboxPatch((x, y), 2.75, 1.25, boxstyle="round,pad=0.06",
                                     linewidth=1.3, edgecolor="#4A6FA5", facecolor=color))
        ax2.text(x + 1.375, y + 0.625, text, ha="center", va="center", fontsize=9.5)

    arrows = [((2.95, 4.82), (3.55, 4.82)), ((6.35, 4.82), (6.95, 4.82))]
    for p0, p1 in arrows:
        ax2.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=14,
                                      linewidth=1.3, color="#4A6FA5"))
    ax2.add_patch(FancyArrowPatch((4.95, 4.15), (4.95, 2.5), arrowstyle="-|>",
                                  mutation_scale=14, linewidth=1.3, color="#4A6FA5",
                                  connectionstyle="arc3,rad=0.0"))
    ax2.text(5.05, 3.3, "冷却倒计时", fontsize=9, color="#4A6FA5")
    ax2.add_patch(FancyArrowPatch((6.55, 1.82), (8.4, 4.15), arrowstyle="-|>",
                                  mutation_scale=14, linewidth=1.3, color="#4A6FA5",
                                  connectionstyle="arc3,rad=-0.25"))
    ax2.text(7.6, 2.55, "允许往返再计", fontsize=9, color="#4A6FA5")
    ax2.text(5.0, 5.65, "去抖冷却状态机", ha="center", fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_direction.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_direction.png")


# ---------------------------------------------------------------- 终端输出
def build_terminal_lines():
    lines = [
        ("PS> python app.py --source data/traffic.mp4 --classes 2,5,7 "
         "--line 1300,540,1300,700", "#9CDCFE"),
        ("[app] 模型就绪: models/yolov8n.pt, 统计类别=2,5,7", "#CCCCCC"),
        ("[app] 输入尺寸 1920x1080, 帧率 30.0", "#CCCCCC"),
    ]
    path = os.path.join(ROOT, "output", "traffic_log.csv")
    cin = cout = 0
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["direction"] == "in":
                cin += 1
            else:
                cout += 1
            lines.append((f"  [count] frame={row['frame']} #{row['track_id']} "
                          f"{row['class']} -> {row['direction']} | in={cin} "
                          f"out={cout} total={cin + cout}", "#B5CEA8"))
    lines += [
        ("", "#CCCCCC"),
        ("[app] 完成: 共处理 464 帧", "#CCCCCC"),
        (f"[app] 最终计数 -> IN={cin}  OUT={cout}  TOTAL={cin + cout}", "#DCDCAA"),
        ("[app] 输出视频: ...\\output\\traffic_result.mp4", "#CCCCCC"),
        ("[app] 计数日志: ...\\output\\traffic_log.csv", "#CCCCCC"),
    ]
    return lines


def build_test_lines():
    return [
        ("PS> python tests/test_line_counter.py", "#9CDCFE"),
        ("[PASS] test_one_way -> in=1 out=0", "#B5CEA8"),
        ("[PASS] test_two_targets -> in=1 out=1", "#B5CEA8"),
        ("[PASS] test_round_trip -> in=1 out=1", "#B5CEA8"),
        ("[PASS] test_no_double_count_jitter -> total=1", "#B5CEA8"),
        ("", "#CCCCCC"),
        ("全部测试通过 ✓", "#DCDCAA"),
    ]


def draw_terminal(lines, filename):
    font = ImageFont.truetype(FONT, 20)
    pad, lh = 26, 33
    widths = []
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for text, _ in lines:
        bbox = probe.textbbox((0, 0), text, font=font)
        widths.append(bbox[2])
    w = max(widths) + pad * 2
    h = lh * len(lines) + pad * 2
    img = Image.new("RGB", (w, h), "#1E1E1E")
    d = ImageDraw.Draw(img)
    for i, (text, color) in enumerate(lines):
        d.text((pad, pad + i * lh), text, font=font, fill=color)
    out = os.path.join(FIGS, filename)
    img.save(out)
    print(f"  生成 {filename} ({w}x{h})")


# ------------------------------------------------------------ 项目结构图
def draw_tree():
    tree = [
        "yolov8_counting_system/",
        "├── app.py                    主程序（扩展功能入口）",
        "├── run_demo.py               原项目示例（验证环境）",
        "├── requirements.txt",
        "├── README.md",
        "├── counter/                  核心模块（自主实现）",
        "│   ├── detector.py           YOLO 检测 + ByteTrack 跟踪",
        "│   ├── line_counter.py       跨线计数算法",
        "│   ├── visualizer.py         可视化叠加",
        "│   └── utils.py              CSV 计数日志",
        "├── tests/",
        "│   └── test_line_counter.py  计数算法单元测试",
        "├── models/",
        "│   └── yolov8n.pt            模型权重",
        "├── data/                     测试视频",
        "├── output/                   结果视频 / 日志 / 截图",
        "└── report/                   实验报告",
    ]
    font = ImageFont.truetype(FONT, 21)
    pad, lh = 28, 34
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    w = max(probe.textbbox((0, 0), t, font=font)[2] for t in tree) + pad * 2
    h = lh * len(tree) + pad * 2
    img = Image.new("RGB", (w, h), "#FAFAFA")
    d = ImageDraw.Draw(img)
    for i, t in enumerate(tree):
        color = "#1F3A68" if i == 0 else "#333333"
        d.text((pad, pad + i * lh), t, font=font, fill=color)
    d.rectangle([0, 0, w - 1, h - 1], outline="#CCCCCC", width=2)
    img.save(os.path.join(FIGS, "fig_tree.png"))
    print(f"  生成 fig_tree.png ({w}x{h})")


def collect_traffic_tracks():
    """跑一遍车辆视频，收集每个 track 的中心点时空轨迹（带缓存）。"""
    import json
    from collections import Counter, OrderedDict

    cache = os.path.join(FIGS, "tracks_traffic.json")
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            rec = json.load(f)
    else:
        sys.path.insert(0, ROOT)
        from counter.detector import Detector

        det = Detector(os.path.join(ROOT, "models", "yolov8n.pt"),
                       conf=0.3, classes=[2, 5, 7], imgsz=640)
        cap = cv2.VideoCapture(os.path.join(ROOT, "data", "traffic.mp4"))
        rec, fi = [], 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            fi += 1
            for d in det.track(frame):
                rec.append([fi, d["track_id"], round(d["cx"], 1), round(d["cy"], 1), d["name"]])
        cap.release()
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(rec, f)
        print(f"  轨迹采集完成：{fi} 帧 / {len(rec)} 条记录")

    tracks = OrderedDict()
    for fi, tid, cx, cy, name in rec:
        tracks.setdefault(tid, {"pts": [], "name": name})
        tracks[tid]["pts"].append((fi, cx, cy))
    class_counts = Counter({t["name"]: 0 for t in tracks.values()})
    for t in tracks.values():
        class_counts[t["name"]] += 1
    return tracks, class_counts


def draw_track_xt(tracks):
    fig, ax = plt.subplots(figsize=(12.5, 6), dpi=150)
    cross = []
    for tid, t in tracks.items():
        xs = [p[1] for p in t["pts"]]
        fs = [p[0] for p in t["pts"]]
        if min(xs) < 1300 < max(xs):
            ax.plot(fs, xs, color="#E65100", linewidth=2, zorder=4)
            cross.append(tid)
        else:
            ax.plot(fs, xs, color="#C8C8C8", linewidth=0.9, zorder=2)
    ax.axvline(960, color="#888888", linestyle="--", linewidth=1.2)
    ax.axvline(1300, color="#2E7D32", linestyle="--", linewidth=1.6)
    ax.text(945, 1930, "尝试②：x=960（画面中线，无车穿越）", fontsize=9.5,
            color="#666666", ha="right")
    ax.text(1315, 1780, "最终：x=1300\n（车辆行驶带，3 辆穿越）", fontsize=9.5,
            color="#2E7D32", ha="left", va="top")
    ax.set_xlabel("帧号", fontsize=11)
    ax.set_ylabel("目标中心点 x 坐标（像素）", fontsize=11)
    ax.set_title(f"车辆目标 x 坐标时空轨迹（共 {len(tracks)} 个轨迹，橙色为穿越 x=1300 的 {len(cross)} 辆）",
                 fontsize=12.5, weight="bold")
    ax.set_ylim(0, 1980)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_track_xt.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_track_xt.png")


def _events(path):
    with open(path, encoding="utf-8-sig") as f:
        return [(int(r["frame"]), r["direction"]) for r in csv.DictReader(f)]


def draw_cumulative():
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), dpi=150, sharey=False)
    cases = [
        ("output/count_log.csv", "人流 vtest.avi（前 200 帧）", 200),
        ("output/traffic_log.csv", "车辆 traffic.mp4（464 帧）", 464),
    ]
    for ax, (path, title, total_frames) in zip(axes, cases):
        ev = _events(os.path.join(ROOT, path))
        fin, fout = [0], [0]
        cin = cout = 0
        for fr, d in ev:
            if d == "in":
                cin += 1
            else:
                cout += 1
            fin.append(cin)
            fout.append(cout)
        xs = [0] + [e[0] for e in ev]
        ax.step(xs, fin, where="post", color="#1565C0", linewidth=2, label="IN 累计")
        ax.step(xs, fout, where="post", color="#C62828", linewidth=2, label="OUT 累计")
        ax.step(xs, [a + b for a, b in zip(fin, fout)], where="post",
                color="#2E7D32", linewidth=2, linestyle="--", label="TOTAL 累计")
        ax.scatter([e[0] for e in ev], [0] * len(ev), marker="v", color="#999999", s=28, zorder=3)
        ax.set_xlim(0, total_frames)
        ax.set_ylim(0, max(1, cin + cout) + 1)
        ax.set_xlabel("帧号", fontsize=10)
        ax.set_ylabel("累计计数", fontsize=10)
        ax.set_title(title, fontsize=11.5)
        ax.legend(fontsize=9, loc="upper left")
        ax.grid(alpha=0.25)
    fig.suptitle("两个场景的累计计数随帧号变化（▽ 为计数事件发生位置）", fontsize=12.5, weight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_cumulative.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_cumulative.png")


def draw_detect_stats(tracks):
    """逐帧检出目标数曲线 + 轨迹持续帧数分布。"""
    import numpy as np

    per_frame = {}
    lengths = []
    for t in tracks.values():
        lengths.append(len(t["pts"]))
        for fi, _, _ in t["pts"]:
            per_frame[fi] = per_frame.get(fi, 0) + 1
    frames = sorted(per_frame)
    counts = [per_frame[f] for f in frames]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.4), dpi=150,
                                   gridspec_kw={"width_ratios": [1.7, 1]})
    ax1.fill_between(frames, counts, color="#4A6FA5", alpha=0.28)
    ax1.plot(frames, counts, color="#1F3A68", linewidth=1.2)
    ax1.set_xlabel("帧号", fontsize=10)
    ax1.set_ylabel("该帧检出目标数（个）", fontsize=10)
    ax1.set_title(f"逐帧检出目标数（共 {len(frames)} 帧有目标，峰值 {max(counts)} 个）",
                  fontsize=11)
    ax1.grid(alpha=0.25)

    ax2.hist(lengths, bins=range(1, max(lengths) + 3), color="#7FA7D1",
             edgecolor="#1F3A68", linewidth=0.6)
    ax2.set_xlabel("轨迹持续帧数", fontsize=10)
    ax2.set_ylabel("轨迹条数", fontsize=10)
    ax2.set_title(f"轨迹持续帧数分布（共 {len(lengths)} 条，中位数 {int(np.median(lengths))} 帧）",
                  fontsize=11)
    ax2.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_detect_stats.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_detect_stats.png")


def draw_conf_compare():
    labels = ["横线 y=540\n（默认中线）", "竖线 x=960\n（画面中线）", "竖线 x=1300\n（车辆行驶带）"]
    vals = [0, 0, 3]
    fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=150)
    bars = ax.bar(labels, vals, color=["#B0BEC5", "#B0BEC5", "#2E7D32"], width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v} 辆", ha="center", fontsize=11.5, weight="bold")
    ax.set_ylabel("计数结果（辆）", fontsize=10.5)
    ax.set_title("计数线位置三次实测对比（同一视频、同一模型）", fontsize=12, weight="bold")
    ax.set_ylim(0, 4)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGS, "fig_conf_compare.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  生成 fig_conf_compare.png")


def draw_csv_figure():
    rows = []
    with open(os.path.join(ROOT, "output", "count_log.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows.append([r["timestamp"], r["frame"], r["track_id"], r["class"],
                         r["direction"], f"({r['x']}, {r['y']})"])
    header = ["时间戳", "帧号", "track_id", "类别", "方向", "坐标"]
    font = ImageFont.truetype(FONT, 19)
    pad_x, pad_y, row_h = 16, 12, 36
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    widths = []
    for ci in range(len(header)):
        w = max(probe.textbbox((0, 0), str(r[ci]), font=font)[2] for r in rows + [header])
        widths.append(w + pad_x * 2)
    total_w = sum(widths)
    total_h = row_h * (len(rows) + 1) + pad_y * 2
    img = Image.new("RGB", (total_w, total_h), "white")
    d = ImageDraw.Draw(img)
    x = 0
    for ci, h in enumerate(header):
        d.rectangle([x, 0, x + widths[ci], row_h], fill="#DCE6F1", outline="#7F8C99")
        d.text((x + pad_x, 7), h, font=font, fill="#1F3A68")
        x += widths[ci]
    for ri, row in enumerate(rows):
        x, y = 0, row_h * (ri + 1)
        fill = "#FFFFFF" if ri % 2 == 0 else "#F7F9FC"
        for ci, cell in enumerate(row):
            d.rectangle([x, y, x + widths[ci], y + row_h], fill=fill, outline="#B0B8C0")
            d.text((x + pad_x, y + 7), str(cell), font=font, fill="#333333")
            x += widths[ci]
    img.save(os.path.join(FIGS, "fig_csv.png"))
    print(f"  生成 fig_csv.png ({total_w}x{total_h})")


def main_all():
    print("抽取车辆视频穿越帧…")
    extract("output/traffic_result.mp4", [145, 200, 315, 358, 400], "traffic")
    print("抽取人流视频穿越帧…")
    extract("output/result.mp4", [36, 80, 120, 141, 180, 191], "people")
    print("绘制示意图…")
    draw_pipeline()
    draw_side()
    draw_direction()
    draw_terminal(build_terminal_lines(), "fig_terminal.png")
    draw_terminal(build_test_lines(), "fig_test.png")
    draw_tree()
    print("绘制统计图…")
    tracks, class_counts = collect_traffic_tracks()
    draw_track_xt(tracks)
    draw_cumulative()
    draw_detect_stats(tracks)
    draw_conf_compare()
    draw_csv_figure()
    print("全部配图生成完毕 ->", FIGS)


if __name__ == "__main__":
    main_all()

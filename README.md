# 基于 YOLOv8 + ByteTrack 的跨线目标计数系统

在开源项目 [ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) 的目标检测能力基础上，自主实现的一个**虚拟计数线目标计数系统**。支持对视频流或摄像头画面中的车辆、行人等目标进行**双向计数**（进入 / 离开），并实时叠加统计面板、检测框、运动轨迹，同时输出结果视频与 CSV 计数日志。

> 本项目是课程实践作业：在跑通原开源项目的基础上，完成了具体的功能扩展，而非仅运行原示例。

## 功能特性

- 基于 YOLOv8（`yolov8n`）的实时目标检测
- 基于 ByteTrack 的多目标跟踪，为每个目标分配稳定 track_id
- **虚拟计数线**：可任意配置一条线段（横/竖/斜线），目标穿越即计数
- **方向判断**：区分目标穿越方向，分别统计进入（IN）和离开（OUT）
- **去抖冷却**：目标穿越后进入冷却期，防止在线附近抖动被重复计数；冷却结束后允许往返再次计数
- 实时可视化：计数线、检测框、类别/置信度/track_id、运动轨迹、统计面板、FPS
- 结果落盘：输出带标注的视频（`.mp4`）+ 计数日志（`.csv`）
- 灵活配置：检测类别、置信度、计数线坐标、输入源均可通过命令行参数调整

## 效果预览

车辆计数（`data/traffic.mp4`，计数线为 x=1300 的竖线）：

![车辆计数效果](output/screenshot_traffic.jpg)

人流计数（`data/vtest.avi`，计数线为画面中间横线）：

![人流计数效果](output/screenshot_people.jpg)

## 环境要求

- Python 3.10 ~ 3.12
- 操作系统：Windows / Linux / macOS（本项目在 Windows 10 + Anaconda 下验证）
- CPU 即可运行（无独立显卡也能实时流畅），有 NVIDIA GPU 更快

## 安装与配置

### 1. 创建虚拟环境并安装依赖

```bash
conda create -n yolo_count python=3.11 -y
conda activate yolo_count
pip install -r requirements.txt
```

> 已验证可用版本：`ultralytics==8.4.98`、`opencv-python==5.0.0.93`、`torch==2.13.0`（CPU 版）。

### 2. 下载模型权重

程序默认从 `models/yolov8n.pt` 加载权重。**首次运行请先把权重放到 `models/` 目录**。

- 方式一（推荐，国内网络）：通过 GitHub 代理直接下载到 `models/` 目录：
  ```
  https://gh-proxy.com/https://github.com/ultralytics/assets/releases/download/v8.4.0/yolov8n.pt
  ```
- 方式二：能正常访问 GitHub 时，直接运行 `python run_demo.py`，ultralytics 会自动下载。
- 方式三：从 HuggingFace 镜像 `https://hf-mirror.com/Ultralytics/YOLOv8/resolve/main/yolov8n.pt` 下载。

### 3. 准备测试视频（可选）

`data/` 目录放入待测视频即可。仓库未附带大视频文件，可自行准备交通/人流视频，或用摄像头（`--source 0`）实时演示。

## 快速开始

```bash
# 1. 先跑通原项目示例，验证环境（检测摄像头/图片/视频）
python run_demo.py --source 0

# 2. 车辆计数（默认统计 car/bus/truck，即类别 2,5,7）
python app.py --source data/traffic.mp4

# 3. 人流计数（只统计 person，类别 0）
python app.py --source data/vtest.avi --classes 0

# 4. 自定义计数线坐标 x1,y1,x2,y2（必须放在目标实际穿越的位置）
python app.py --source data/traffic.mp4 --line 1300,540,1300,700

# 5. 只写文件不弹窗（适合无显示器/批处理）
python app.py --source data/traffic.mp4 --no-show
```

运行后结果保存在 `output/`：`result.mp4`（带标注视频）、`count_log.csv`（计数日志）。

### 常用参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--source` | `0` | 输入源：`0` 为摄像头，或视频/图片路径 |
| `--weights` | `models/yolov8n.pt` | 模型权重路径 |
| `--classes` | `2,5,7` | 统计的类别 id 或名字，逗号分隔（`0`=人，`2`=car，`5`=bus，`7`=truck） |
| `--conf` | `0.35` | 检测置信度阈值 |
| `--line` | 画面中间横线 | 计数线坐标 `x1,y1,x2,y2` |
| `--output` | `output/result.mp4` | 输出视频路径 |
| `--csv` | `output/count_log.csv` | 计数日志 CSV 路径 |
| `--max-frames` | `0` | 只处理前 N 帧（0=不限制） |
| `--no-show` | 关闭 | 不弹窗显示，仅写文件 |

## 项目结构

```
yolov8_counting_system/
├── app.py                  # 主程序入口（扩展功能）
├── run_demo.py             # 原项目示例：验证环境
├── requirements.txt
├── README.md
├── counter/                # 核心模块（自主实现的功能扩展）
│   ├── __init__.py
│   ├── detector.py         # YOLO 检测 + ByteTrack 跟踪封装
│   ├── line_counter.py     # 跨线计数核心算法
│   ├── visualizer.py       # 可视化叠加
│   └── utils.py            # CSV 计数日志
├── tests/
│   └── test_line_counter.py # 计数算法单元测试
├── models/
│   └── yolov8n.pt          # 模型权重（需自行下载）
├── data/                   # 测试视频
├── demo/                   # 演示视频（720p，可直接播放）
├── output/                 # 输出视频、CSV、截图
└── report/
    └── report.html         # 实验报告
```

## 算法说明（核心扩展）

跨线计数基于以下思路（详见实验报告）：

1. **侧别判断**：用叉积判断目标中心点落在计数线的哪一侧。
2. **穿越检测**：当目标上一帧与当前帧侧别相反，判定为穿越计数线。
3. **方向判断**：穿越瞬间用目标位移向量在计数线法向上的投影正负，区分 IN / OUT。
4. **去抖冷却**：穿越后给目标加冷却帧数，避免线附近抖动重复计数。

## 实验报告

完整实验报告提供两种格式：

- Word 版：`report/实验报告-基于YOLOv8的跨线目标计数系统.docx`（A4 版式、宋体正文、24 张配图、8 张表格、附录 A 附全部 539 行源码）
- HTML 版：[report/report.html](report/report.html)（浏览器打开即可，内容与 Word 版一致）

报告内含系统数据流图、跨线计数原理示意图、去抖冷却状态机、车辆/人流多帧穿越截图、轨迹时空图、累计计数曲线、类别分布、计数线调参对比、实际终端运行输出、项目结构图，以及环境配置踩坑与计数线调参的完整排查记录；附录 A 收录 `app.py`、`counter/` 全部模块、单元测试与 `run_demo.py` 源码。

配图与文档的生成脚本在 `report/` 下：`make_figures.py`（批量生成 24 张配图）、`build_appendix.py`（把源码写入附录）、`polish_docx.py`（docx 中文排版精修）、`verify_docx.py`（排版校验）。

## 参考

- 原开源项目：[ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- ByteTrack 跟踪器：随 ultralytics 内置

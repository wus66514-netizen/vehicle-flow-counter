"""把项目源码作为附录写入 report.html（幂等：重复运行只替换附录区块）。"""
import html
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "report", "report.html")
START = "<!-- AUTO_APPENDIX_START -->"
END = "<!-- AUTO_APPENDIX_END -->"

FILES = [
    ("A.1", "app.py", "主程序入口：串联检测、跟踪、计数、可视化与结果落盘"),
    ("A.2", "counter/detector.py", "YOLOv8 检测与 ByteTrack 跟踪封装"),
    ("A.3", "counter/line_counter.py", "跨线计数核心算法（侧别判断、方向判别、去抖冷却）"),
    ("A.4", "counter/visualizer.py", "可视化叠加：计数线、检测框、轨迹、统计面板"),
    ("A.5", "counter/utils.py", "计数事件 CSV 日志"),
    ("A.6", "tests/test_line_counter.py", "计数算法单元测试（4 个用例）"),
    ("A.7", "run_demo.py", "原开源项目示例，用于验证环境与基础检测能力"),
]


def build():
    parts = [
        START,
        "<h2>附录 A　完整源代码</h2>",
        "<p>为便于审阅，此处附上项目全部核心源码（共 7 个文件）。代码与 GitHub 仓库 "
        "https://github.com/wus66514-netizen/vehicle-flow-counter 完全一致，"
        "其中 <code>counter/line_counter.py</code> 为跨线计数算法的自主实现，"
        "<code>app.py</code> 为功能扩展的主程序；<code>run_demo.py</code> 为原开源项目的调用示例。</p>",
    ]
    for idx, rel, desc in FILES:
        path = os.path.join(ROOT, rel.replace("/", os.sep))
        with open(path, encoding="utf-8") as f:
            code = f.read()
        n = len(code.splitlines())
        parts.append(f"<h3>{idx} {rel}（{desc}，共 {n} 行）</h3>")
        parts.append(f"<pre><code>{html.escape(code)}</code></pre>")
    parts.append(END)
    return "\n".join(parts)


def main():
    with open(HTML, encoding="utf-8") as f:
        page = f.read()
    block = build()
    if START in page and END in page:
        head, rest = page.split(START, 1)
        _, tail = rest.split(END, 1)
        page = head + block + tail
    else:
        page = page.replace("</body>", block + "\n</body>")
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"附录已写入 {HTML}，共 {len(FILES)} 个源码文件，"
          f"HTML 体积 {os.path.getsize(HTML) / 1024:.0f} KB")


if __name__ == "__main__":
    main()

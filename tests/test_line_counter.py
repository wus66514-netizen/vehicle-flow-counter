"""跨线计数算法的白盒单元测试：用合成轨迹验证计数逻辑。

运行: python tests/test_line_counter.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from counter.line_counter import LineCounter  # noqa: E402


def det(tid, cx, cy, name="car"):
    return {"track_id": tid, "cx": cx, "cy": cy, "name": name,
            "cls": 2, "conf": 0.9, "bbox": (0, 0, 0, 0)}


def test_one_way():
    """目标从计数线上方下移到下方，应计 1 次 in。"""
    c = LineCounter((100, 300), (900, 300), cooldown=25)
    for y in [200, 240, 280, 320, 360, 400]:
        c.update([det(1, 500, y)])
    assert c.counts_in == 1, f"期望 in=1, 实际 {c.counts_in}"
    assert c.counts_out == 0
    print("[PASS] test_one_way -> in=1 out=0")


def test_two_targets():
    """两个目标反向穿越，应分别计入 in 和 out。"""
    c = LineCounter((100, 300), (900, 300), cooldown=25)
    # 目标1 下移
    for y in [200, 260, 320, 380]:
        c.update([det(1, 500, y)])
    # 目标2 上移
    for y in [400, 340, 280, 220]:
        c.update([det(2, 500, y)])
    assert c.counts_in == 1, c.counts_in
    assert c.counts_out == 1, c.counts_out
    print("[PASS] test_two_targets -> in=1 out=1")


def test_round_trip():
    """同一目标先下移再上移（冷却结束后），应计 in=1 out=1。"""
    c = LineCounter((100, 300), (900, 300), cooldown=5)
    for y in [200, 250, 300, 350, 400]:
        c.update([det(1, 500, y)])
    assert c.counts_in == 1 and c.counts_out == 0
    # 在下方徘徊足够帧，让冷却结束
    for _ in range(8):
        c.update([det(1, 500, 400)])
    assert c.tracks[1]["counted"] is False, "冷却应已结束"
    # 上移返回
    for y in [400, 350, 300, 250, 200]:
        c.update([det(1, 500, y)])
    assert c.counts_in == 1 and c.counts_out == 1, (c.counts_in, c.counts_out)
    print("[PASS] test_round_trip -> in=1 out=1")


def test_no_double_count_jitter():
    """目标穿越后在线附近抖动，冷却期内不应重复计数。"""
    c = LineCounter((100, 300), (900, 300), cooldown=30)
    ys = [200, 250, 300, 310, 290, 310, 295, 320, 300, 310, 340]
    for y in ys:
        c.update([det(1, 500, y)])
    assert c.counts_in + c.counts_out == 1, (c.counts_in, c.counts_out)
    print("[PASS] test_no_double_count_jitter -> total=1")


if __name__ == "__main__":
    test_one_way()
    test_two_targets()
    test_round_trip()
    test_no_double_count_jitter()
    print("\n全部测试通过 ✓")

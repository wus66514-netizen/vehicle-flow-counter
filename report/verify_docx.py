"""校验生成 docx 的排版效果。"""
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm

doc = Document(sys.argv[1])
s = doc.sections[0]
print(f"页面: {s.page_width.cm:.1f} x {s.page_height.cm:.1f} cm, "
      f"边距 上下{s.top_margin.cm:.1f}/{s.bottom_margin.cm:.1f} 左右{s.left_margin.cm:.1f}/{s.right_margin.cm:.1f}")
print(f"页脚: {s.footer.paragraphs[0].text or '(页码域)'}")
print("-" * 70)
print("前 14 个段落：")
for i, p in enumerate(doc.paragraphs[:14]):
    rpr = p.style.element.find(qn("w:rPr"))
    ea = ""
    if rpr is not None:
        f = rpr.find(qn("w:rFonts"))
        if f is not None:
            ea = f.get(qn("w:eastAsia")) or ""
    ppr = p._p.pPr
    ind = ""
    if ppr is not None:
        e = ppr.find(qn("w:ind"))
        if e is not None:
            ind = e.get(qn("w:firstLineChars")) or ""
    print(f"[{i:2}] style={p.style.name:<16} ea={ea:<6} 缩进字符={ind or '-'} "
          f"对齐={p.alignment} | {p.text[:34]}")

print("-" * 70)
for ti, t in enumerate(doc.tables):
    print(f"表{ti+1}: {len(t.rows)}行 x {len(t.columns)}列  表头='{t.rows[0].cells[0].text[:12]}'")

print("-" * 70)
for i, sh in enumerate(doc.inline_shapes):
    print(f"图片{i+1}: {sh.width.cm:.2f} x {sh.height.cm:.2f} cm")
print(f"总段落={len(doc.paragraphs)} 表格={len(doc.tables)} 图片={len(doc.inline_shapes)}")

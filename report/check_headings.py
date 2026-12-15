"""检查各级标题是否被套用了列表编号（numPr），并统计图片数量。"""
import sys

from docx import Document
from docx.oxml.ns import qn

doc = Document(sys.argv[1])
bad = []
for p in doc.paragraphs:
    name = p.style.name
    if not name.startswith("Heading"):
        continue
    ppr = p._p.pPr
    num = ppr.find(qn("w:numPr")) if ppr is not None else None
    if num is not None:
        bad.append((name, p.text[:30]))
print("带列表编号的标题数:", len(bad))
for b in bad[:10]:
    print("  ", b)
print("图片总数:", len(doc.inline_shapes))

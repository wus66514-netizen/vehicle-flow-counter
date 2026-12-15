"""把 pandoc 生成的原始 docx 精修为中文实验报告排版。

处理内容：
1. 页面：A4，上下左右 2.5cm 页边距
2. 字体：正文中文宋体 / 西文 Times New Roman，10.5pt；标题黑体加粗
3. 段落：正文首行缩进 2 字符，1.5 倍行距
4. 表格：全部加细边框、表头浅蓝底纹、单元格 9pt、整表居中
5. 图片：宽度超过页面可用宽度时等比缩到 15cm
6. 题注（"表 N ..." / "图 N ..."）：居中、小五号
7. 页脚：居中页码
"""
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

SONG = "宋体"
HEI = "黑体"
WEST = "Times New Roman"
CONTENT_WIDTH_CM = 16.0  # A4 21cm - 左右各 2.5cm


def set_run_font(rpr_owner, ascii_font, ea_font, size_pt=None, bold=None):
    """给 style 或 run 设置中英文字体。"""
    if hasattr(rpr_owner, "font"):
        font = rpr_owner.font
        font.name = ascii_font
        if size_pt is not None:
            font.size = Pt(size_pt)
        if bold is not None:
            font.bold = bold
        rpr = rpr_owner.element.get_or_add_rPr()
    else:
        rpr = rpr_owner
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), ascii_font)
    rfonts.set(qn("w:hAnsi"), ascii_font)
    rfonts.set(qn("w:eastAsia"), ea_font)


def first_line_indent_chars(paragraph, chars=2):
    """首行缩进按字符数（Word 的"缩进 2 字符"）。"""
    ppr = paragraph._p.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    ind.set(qn("w:firstLineChars"), str(chars * 100))
    ind.set(qn("w:firstLine"), str(int(chars * 210)))


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "808080")
        borders.append(el)


def shade_cell(cell, fill="DCE6F1"):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr, fld_sep, text, fld_end):
        run._r.append(el)
    set_run_font(run, WEST, SONG, 9)


def main(src, dst):
    doc = Document(src)

    # 1. 页面设置
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        add_page_number_footer(section)

    # 2. 样式字体
    styles = doc.styles
    normal = styles["Normal"]
    set_run_font(normal, WEST, SONG, 10.5)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(3)

    heading_specs = {
        "Heading 1": (HEI, 16, True),
        "Heading 2": (HEI, 14, True),
        "Heading 3": (HEI, 12, True),
    }
    for name, (ea, size, bold) in heading_specs.items():
        try:
            st = styles[name]
        except KeyError:
            continue
        set_run_font(st, WEST, ea, size, bold)
        st.font.color.rgb = None
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.first_line_indent = Pt(0)
        st.paragraph_format.keep_with_next = False

    # 3. 逐段处理
    body_styles = {"Body Text", "First Paragraph", "Normal", "Compact"}

    # 删掉 pandoc 由 <title> 生成的、与后续 H1 重复的 Title 段落
    paras = list(doc.paragraphs)
    for i, para in enumerate(paras[:-1]):
        if para.style.name == "Title" and paras[i + 1].text.strip() == para.text.strip():
            para._element.getparent().remove(para._element)

    for para in doc.paragraphs:
        text = para.text.strip()
        name = para.style.name if para.style else ""
        # 副标题行 / 封面信息行居中
        if (text.startswith("计算机视觉课程实践") or text.startswith("姓名：")
                or text.startswith("GitHub 仓库")):
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            ppr = para._p.get_or_add_pPr()
            ind = ppr.find(qn("w:ind"))
            if ind is not None:
                ind.set(qn("w:firstLineChars"), "0")
                ind.set(qn("w:firstLine"), "0")
            for r in para.runs:
                set_run_font(r, WEST, SONG, 12)
            continue        # 大标题：含"实验报告"的 Heading 1 居中放大
        if name == "Heading 1" and "实验报告" in text:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in para.runs:
                set_run_font(r, WEST, HEI, 18, True)
            continue
        # 题注
        if text.startswith("表 ") or text.startswith("图 "):
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            first_line_indent_chars(para, 0)
            ppr = para._p.get_or_add_pPr()
            ind = ppr.find(qn("w:ind"))
            if ind is not None:
                ind.set(qn("w:firstLine"), "0")
            for r in para.runs:
                set_run_font(r, WEST, SONG, 9)
            continue
        # 图片段落
        if para._p.findall(".//" + qn("w:drawing")):
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.first_line_indent = Pt(0)
            continue
        # 代码块（附录源码）：等宽字体、紧凑行距、不缩进
        if name.startswith("Source Code"):
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.left_indent = Cm(0.3)
            para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.space_before = Pt(0)
            para.paragraph_format.space_after = Pt(0)
            for r in para.runs:
                set_run_font(r, "Consolas", SONG, 8)
            continue
        # 正文
        if name in body_styles and text and not name.startswith("Heading"):
            if para.style.name != "Source Code":
                first_line_indent_chars(para, 2)
                for r in para.runs:
                    set_run_font(r, WEST, SONG, 10.5)

    # 4. 表格精修
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        set_table_borders(table)
        for ri, row in enumerate(table.rows):
            row.allow_break_across_pages = False if hasattr(row, "allow_break_across_pages") else None
            for cell in row.cells:
                if ri == 0:
                    shade_cell(cell)
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent = Pt(0)
                    p.paragraph_format.line_spacing = 1.15
                    p.paragraph_format.space_before = Pt(1)
                    p.paragraph_format.space_after = Pt(1)
                    for r in p.runs:
                        set_run_font(r, WEST, SONG, 9, True if ri == 0 else None)

    # 5. 图片宽度限制
    max_w = Cm(CONTENT_WIDTH_CM)
    for shape in doc.inline_shapes:
        if shape.width > max_w:
            ratio = max_w / shape.width
            shape.width = int(shape.width * ratio)
            shape.height = int(shape.height * ratio)

    doc.save(dst)
    print(f"OK -> {dst}")
    print(f"段落数={len(doc.paragraphs)} 表格数={len(doc.tables)} 图片数={len(doc.inline_shapes)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

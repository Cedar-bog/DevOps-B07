"""Build the editable report from explicitly curated, non-secret source text.

Reads content.json only. Does not inspect runtime configuration or run services.
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).with_name("content.json")
OUT = ROOT / "output" / "docx"
TEMP = ROOT / "tmp" / "report-draft"
DOCX = OUT / "DevOps课程期末项目报告_初稿.docx"


def font_properties(element, *, east="宋体"):
    rpr = element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for key in ["asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"]:
        fonts.attrib.pop(qn("w:" + key), None)
    for key, value in [("ascii", "Times New Roman"), ("hAnsi", "Times New Roman"), ("eastAsia", east)]:
        fonts.set(qn("w:" + key), value)


def style_document(doc):
    for name in ["Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Caption", "Header", "Footer"]:
        st = doc.styles[name]
        st.font.name = "Times New Roman"
        st.font.color.rgb = RGBColor.from_string("000000")
        font_properties(st.element)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.1
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.widow_control = True
    for name, size in [("Title", 23), ("Heading 1", 17), ("Heading 2", 13)]:
        st = doc.styles[name]
        st.font.size = Pt(size)
        st.font.bold = True
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before = Pt(9 if name == "Heading 2" else 0)
        st.paragraph_format.space_after = Pt(7)
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    doc.styles["Caption"].font.size = Pt(10)
    doc.styles["Caption"].font.italic = False
    for name in ["Header", "Footer"]:
        doc.styles[name].font.size = Pt(9)


def setup_section(section):
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.1)
    section.bottom_margin = Cm(2.1)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.header_distance = Cm(0.9)
    section.footer_distance = Cm(0.9)


def table(doc, headers, rows, widths, *, size=10.2):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for cell, text, width in zip(t.rows[0].cells, headers, widths):
        cell.width = Inches(width)
        cell.text = text
    for data in rows:
        cells = t.add_row().cells
        for cell, text, width in zip(cells, data, widths):
            cell.width = Inches(width)
            cell.text = str(text)
    borders = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        e = OxmlElement("w:" + edge)
        for key, val in [("val", "single"), ("sz", "4"), ("color", "D9D9D9")]:
            e.set(qn("w:" + key), val)
        borders.append(e)
    t._tbl.tblPr.append(borders)
    for idx, row in enumerate(t.rows):
        cant = OxmlElement("w:cantSplit")
        row._tr.get_or_add_trPr().append(cant)
        if idx == 0:
            repeat = OxmlElement("w:tblHeader")
            row._tr.get_or_add_trPr().append(repeat)
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            props = cell._tc.get_or_add_tcPr()
            margins = OxmlElement("w:tcMar")
            for edge in ["top", "left", "bottom", "right"]:
                e = OxmlElement("w:" + edge)
                e.set(qn("w:w"), "75")
                e.set(qn("w:type"), "dxa")
                margins.append(e)
            props.append(margins)
            if idx == 0:
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "ECEFF2")
                props.append(shd)
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.02
                p.paragraph_format.keep_with_next = idx == 0
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.bold = idx == 0
                    font_properties(r._r)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 0.1
    p.add_run().font.size = Pt(1)
    return t


def link(doc, label, url):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True))
    run = OxmlElement("w:r")
    font_properties(run)
    rpr = run.get_or_add_rPr()
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "174D7A")
    rpr.append(color)
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    hyperlink.append(run)
    p._p.append(hyperlink)
    return p


def diagram():
    im = Image.new("RGB", (1760, 620), "white")
    d = ImageDraw.Draw(im)
    regular = "C:/Windows/Fonts/msyh.ttc"
    bold = "C:/Windows/Fonts/msyhbd.ttc"
    title = ImageFont.truetype(bold, 35)
    body = ImageFont.truetype(regular, 27)
    small = ImageFont.truetype(regular, 25)
    boxes = [
        (25, "DRAFT", "B07", "Dockerfile / 镜像"),
        (465, "BuildChecker", "A07", "全量报告 / 基线缓存"),
        (905, "EChecker", "A07", "增量报告 / MD"),
        (1345, "MDFixer", "B07", "补丁 / 验证结果"),
    ]
    for x, name, team, output in boxes:
        fill = "#EBF2F7" if team == "B07" else "#F1F2F3"
        d.rounded_rectangle((x, 45, x + 385, 225), radius=12, fill=fill, outline="#688295", width=3)
        for y, txt, font in [(70, name, title), (124, team, body), (173, output, small)]:
            d.text((x + 192, y), txt, anchor="mt", font=font, fill="#182C3C")
    for x in [410, 850, 1290]:
        d.line((x + 6, 135, x + 43, 135), fill="#344C5F", width=5)
        d.polygon([(x + 46, 135), (x + 31, 125), (x + 31, 145)], fill="#344C5F")
    d.line((1537, 225, 1537, 284, 900, 284), fill="#344C5F", width=4)
    d.polygon([(887, 284), (902, 275), (902, 293)], fill="#344C5F")
    d.rounded_rectangle((400, 258, 875, 344), radius=8, fill="#F4F5F6", outline="#8C9BA5", width=2)
    d.text((637, 280), "A07 独立复检与功能检查", anchor="mt", font=body, fill="#182C3C")
    d.text((925, 309), "应用补丁后复检", font=small, fill="#344C5F")
    d.rounded_rectangle((40, 390, 1720, 557), radius=10, fill="#F8F9FA", outline="#B2BDC6", width=2)
    d.text((880, 418), "协作约束：异步 Job / Schema / trace_id / 幂等键", anchor="mt", font=body, fill="#182C3C")
    d.text((880, 470), "产物交接：artifact URI + SHA-256 + commit + configuration_id", anchor="mt", font=body, fill="#182C3C")
    TEMP.mkdir(parents=True, exist_ok=True)
    p = TEMP / "architecture.png"
    im.save(p)
    return p


def add_block(doc, block, figures, *, appendix=False):
    kind = block["kind"]
    if kind == "h":
        doc.add_heading(block["text"], 2)
    elif kind == "p":
        p = doc.add_paragraph(block["text"])
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif kind == "note":
        p = doc.add_paragraph(block["text"])
        for r in p.runs:
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor.from_string("444444")
    elif kind == "placeholder":
        p = doc.add_paragraph()
        p.paragraph_format.keep_together = True
        p.paragraph_format.space_before = Pt(4)
        run = p.add_run("【待补充 " + block["id"] + "】")
        run.bold = True
        run.font.color.rgb = RGBColor.from_string("855100")
        p.add_run(block["text"].removeprefix("待补充："))
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "FFF5DF")
        p._p.get_or_add_pPr().append(shd)
        for r in p.runs:
            r.font.size = Pt(10.5)
            font_properties(r._r)
    elif kind == "table":
        table(doc, block["headers"], block["rows"], block["widths"], size=9.7 if appendix or block.get("dense") else 10.2)
    elif kind == "code":
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.03
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(7)
        run = p.add_run(block["text"])
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        font_properties(run._r)
        for attr in ["ascii", "hAnsi"]:
            run._r.get_or_add_rPr().find(qn("w:rFonts")).set(qn("w:" + attr), "Consolas")
    elif kind == "figure":
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(figures[block["name"]]), width=Inches(6.2))
        doc.add_paragraph(block["caption"], "Caption")
    elif kind == "link":
        link(doc, block["label"], block["url"])
    else:
        raise ValueError(kind)


def main():
    content = json.loads(SOURCE.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    figures = {"architecture": diagram()}
    doc = Document()
    style_document(doc)
    setup_section(doc.sections[0])
    doc.core_properties.title = content["title"]
    doc.core_properties.subject = content["subtitle"]
    doc.core_properties.author = "DevOps B07"
    doc.core_properties.keywords = "DevOps, B07, DRAFT, MDFixer, 材料整理初稿"
    p = doc.add_paragraph("南京大学 2026 年秋季 DevOps 课程")
    p.paragraph_format.space_before = Pt(48)
    p.paragraph_format.space_after = Pt(26)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(content["title"], "Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(content["subtitle"])
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(25)
    for r in p.runs:
        r.font.size = Pt(16)
    p = doc.add_paragraph("B07 组")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(15)
    for r in p.runs:
        r.font.size = Pt(16)
        r.bold = True
    table(doc, ["姓名", "学号", "GitHub"], content["members"], [1.4, 2.3, 2.5], size=12)
    p = doc.add_paragraph("配对组：A07（BuildChecker / EChecker）")
    p.paragraph_format.space_before = Pt(22)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = link(doc, content["repository"], content["repository"])
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(content["date"])
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    p = doc.add_paragraph("材料整理初稿")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].bold = True
    p = doc.add_paragraph("含待补充占位，供小组核对与完善")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph("正文 9 节，附录 A 为证据索引，附录 B 为待补清单。\n本稿按已有材料编写，尚未补齐的发布验收内容已明确标注。")
    p.paragraph_format.space_before = Pt(24)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in p.runs:
        r.font.size = Pt(10.5)

    body_section = doc.add_section(WD_SECTION_START.NEW_PAGE)
    setup_section(body_section)
    body_section.header.is_linked_to_previous = False
    body_section.footer.is_linked_to_previous = False
    header = body_section.header.paragraphs[0]
    header.text = "DevOps B07 课程期末项目报告"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    page_type = OxmlElement("w:pgNumType")
    page_type.set(qn("w:start"), "1")
    body_section._sectPr.append(page_type)
    footer = body_section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("材料整理初稿    ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    footer.add_run("    B07")
    for i, page in enumerate(content["pages"]):
        if i:
            doc.add_page_break()
        doc.add_heading(page["title"], 1)
        for block in page["blocks"]:
            count = len(doc.paragraphs)
            add_block(doc, block, figures, appendix=page.get("appendix", False))
            if page.get("appendix"):
                for p in doc.paragraphs[count:]:
                    if p.text:
                        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                        p.paragraph_format.line_spacing = 1.03
                        p.paragraph_format.space_after = Pt(4)
                        for run in p.runs:
                            if p.style.name == "Heading 2":
                                run.font.size = Pt(12)
                            elif block["kind"] not in ["placeholder", "note", "code"]:
                                run.font.size = Pt(11)
    doc.save(DOCX)
    print("DOCX", DOCX)
    print("SOURCE_PAGES", len(content["pages"]), "BODY_SECTIONS", sum(not p.get("appendix") for p in content["pages"]))


if __name__ == "__main__":
    main()

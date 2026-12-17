"""Create the classroom speech from its curated text; never run the project."""

import importlib.util
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("report_layout", ROOT / "reports/final-report/build_report.py")
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
SOURCE = Path(__file__).with_name("content.json")
TARGET = ROOT / "output/docx/DevOps课堂汇报讲稿_B07_初稿.docx"


def note(doc, text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(5)
    for r in p.runs:
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor.from_string("555555")
    return p


def main():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    doc = Document()
    layout.style_document(doc)
    layout.setup_section(doc.sections[0])
    normal = doc.styles["Normal"].paragraph_format
    normal.line_spacing = 1.15
    normal.space_after = Pt(5)
    doc.core_properties.title = data["title"]
    doc.core_properties.subject = data["subtitle"]
    doc.core_properties.author = "DevOps B07"
    sec = doc.sections[0]
    sec.header.paragraphs[0].text = "DevOps B07 课堂汇报讲稿"
    sec.header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run("排练初稿    ")
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    footer._p.append(fld)

    doc.add_heading(data["title"], 0)
    p = doc.add_paragraph(data["subtitle"])
    p.runs[0].font.size = Pt(15)
    doc.add_paragraph(data["date"])
    doc.add_heading("使用与计时说明（不朗读）", 1)
    doc.add_paragraph("按单人主讲编写，也可在段落边界换人。正文是可直接练习的口述稿；灰色提示、附录答问和待补表用于准备，不作为连续朗读内容。全稿依据已有报告及证据整理，不依赖 PPT 或现场运行。")
    layout.table(doc, ["部分", "时间", "排练安排"], data["rehearsal"], [1.15, 1.65, 3.4], size=10.2)
    doc.add_heading("主讲路线", 2)
    layout.table(doc, ["段落", "建议累计时间"], [[s["title"], s["time"]] for s in data["sections"]], [4.7, 1.5], size=10.2)
    note(doc, "语速说明：正文约 2,900 个汉字，另含英文术语、数字和标点，全文约 3,800 字符。累计时间是排练目标，需以实际朗读和演示计时校准。")

    doc.add_page_break()
    doc.add_heading("主讲正文", 1)
    for s in data["sections"]:
        doc.add_heading(s["title"], 2)
        p = note(doc, "【建议时间 " + s["time"] + "；提示不朗读】" + s["cue"])
        p.paragraph_format.keep_with_next = True
        for text in s["paragraphs"]:
            p = doc.add_paragraph(text)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    note(doc, "——主讲正文结束；以下内容为准备材料，不计入连续主讲时长。——")

    doc.add_page_break()
    doc.add_heading("附录 A 可能的答问与证据定位", 1)
    note(doc, "答案以当前材料为边界。遇到没有运行记录支撑的问题，说明证据范围，不临场补造数据。成员应能解释自己的工作，也应了解整条协作链路。")
    for i, item in enumerate(data["questions"], 1):
        p = doc.add_paragraph(str(i) + ". " + item["q"])
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(7)
        p.runs[0].bold = True
        p = doc.add_paragraph(item["a"])
        p.paragraph_format.keep_with_next = True
        for r in p.runs:
            r.font.size = Pt(11)
        note(doc, "证据定位：" + item["source"])

    doc.add_page_break()
    doc.add_heading("附录 B 待补材料与讲稿替换位置", 1)
    doc.add_paragraph("材料尚未补齐时，正文中的限制说明就是当前可使用的表述。补齐后按事实替换对应位置，不需要整篇重写。P 编号与期末项目报告一致。")
    layout.table(doc, ["编号 / 位置", "待补材料", "替换方式"], data["pending"], [1.25, 2.5, 2.45], size=10)
    doc.add_heading("完整性问题备答（不主动展开）", 2)
    note(doc, "E12 抽查 14 个文件中，README.md 和 E12-联调记录.md 与 manifest 不匹配，尚待确认；这不等于运行结果失败。不能声称清单全部通过，也不能把接收后生成的摘要当作云端传输前后校验。")
    doc.add_heading("本稿依据", 2)
    note(doc, "期末项目报告初稿（2026-12-17）；report-001-evidence.zip；b07-handoff-e12.zip；课程期末要求更新版（每组 18 分钟以内）。沿用报告已经核对的事实与占位，未新增项目运行或验收结论。")
    for label, url in data["source_links"]:
        layout.link(doc, label, url)
    note(doc, "AI 使用说明：本稿由 Codex 协助将已整理报告转为口述表达，并生成答问与排练提示；需由小组按实际贡献和补充证据审阅。")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    doc.save(TARGET)
    print(TARGET)


if __name__ == "__main__":
    main()

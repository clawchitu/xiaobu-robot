"""把 docs/总体规划.md 转成 Word。

用法：python md2docx.py 总体规划.md 小布同学-总体规划.docx
支持：标题、段落、粗体/斜体/行内代码/链接、有序和无序列表（可嵌套）、表格、图片、代码块、引用块、
以及 <!-- landscape --> / <!-- portrait --> 切换横竖版（给宽表格用）。
"""
import os
import re
import sys

import mistune
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CJK = "PingFang SC"
LATIN = "Helvetica Neue"
MONO = "Menlo"
INK = RGBColor(0x22, 0x26, 0x2B)
MUTED = RGBColor(0x5F, 0x66, 0x6D)
ACCENT = RGBColor(0x9A, 0x5B, 0x0B)  # 暖棕，标题用
HEAD_FILL = "F3EDE2"
ZEBRA_FILL = "FAF8F4"
QUOTE_FILL = "F6F3EC"
CODE_FILL = "F4F4F2"
BORDER = "CFC8BA"


def set_font(run, size=None, bold=None, italic=None, color=None, mono=False):
    f = run.font
    f.name = MONO if mono else LATIN
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), CJK)
    rfonts.set(qn("w:ascii"), MONO if mono else LATIN)
    rfonts.set(qn("w:hAnsi"), MONO if mono else LATIN)
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    if color is not None:
        f.color.rgb = color


def shade(element_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def para_border_left(p, color="C9A25E", size=18, space=8):
    ppr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), str(size))
    left.set(qn("w:space"), str(space))
    left.set(qn("w:color"), color)
    pbdr.append(left)
    ppr.append(pbdr)


def text_width(s):
    w = 0
    for ch in s:
        w += 2 if ord(ch) > 0x2E80 else 1
    return w


def plain(children):
    out = []
    for c in children or []:
        if "raw" in c:
            out.append(c["raw"])
        elif c.get("type") in ("softbreak", "linebreak"):
            out.append(" ")
        else:
            out.append(plain(c.get("children")))
    return "".join(out)


class Builder:
    def __init__(self, base_dir):
        self.base = base_dir
        self.doc = Document()
        self.body_size = 10.5
        self._setup()
        self.landscape = False

    # ---------- 页面和样式 ----------
    def _setup(self):
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        for side in ("left_margin", "right_margin"):
            setattr(sec, side, Cm(2.0))
        sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.0)
        st = self.doc.styles["Normal"]
        st.font.name = LATIN
        st.font.size = Pt(self.body_size)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), CJK)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.35
        sizes = {1: 20, 2: 15, 3: 12.5, 4: 11}
        for lvl, size in sizes.items():
            hs = self.doc.styles[f"Heading {lvl}"]
            hs.font.name = LATIN
            hs.font.size = Pt(size)
            hs.font.bold = True
            hs.font.color.rgb = ACCENT if lvl <= 2 else INK
            rpr = hs.element.get_or_add_rPr()
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.append(rfonts)
            for k in ("w:eastAsia", "w:ascii", "w:hAnsi"):
                rfonts.set(qn(k), CJK if k == "w:eastAsia" else LATIN)
            hs.paragraph_format.space_before = Pt({1: 22, 2: 16, 3: 12, 4: 8}[lvl])
            hs.paragraph_format.space_after = Pt({1: 10, 2: 8, 3: 6, 4: 4}[lvl])
            hs.paragraph_format.keep_with_next = True
        self._footer(sec)

    def _footer(self, sec):
        p = sec.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            r = p.add_run()
            if tag:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), tag)
                r._r.append(fc)
            else:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = txt
                r._r.append(it)
            set_font(r, size=9, color=MUTED)

    def usable_width_cm(self):
        return 25.7 if self.landscape else 17.0

    def switch_orientation(self, landscape):
        if landscape == self.landscape:
            return
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        if landscape:
            sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
        else:
            sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.0)
        sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(1.8)
        self.landscape = landscape

    # ---------- 行内 ----------
    def inline(self, p, children, size=None, bold=None, italic=None, color=None):
        for c in children or []:
            t = c["type"]
            if t == "text":
                r = p.add_run(c["raw"])
                set_font(r, size=size, bold=bold, italic=italic, color=color)
            elif t == "strong":
                self.inline(p, c["children"], size, True, italic, color)
            elif t == "emphasis":
                self.inline(p, c["children"], size, bold, True, color)
            elif t == "codespan":
                r = p.add_run(c["raw"])
                set_font(r, size=(size or self.body_size) - 0.5, bold=bold, mono=True, color=RGBColor(0x7A, 0x3E, 0x0A))
            elif t == "link":
                self.inline(p, c["children"], size, bold, italic, RGBColor(0x2F, 0x5F, 0xA8))
            elif t in ("softbreak",):
                pass
            elif t == "linebreak":
                p.add_run().add_break()
            elif t == "image":
                self.image(c, p)
            elif "children" in c:
                self.inline(p, c["children"], size, bold, italic, color)
            elif "raw" in c:
                r = p.add_run(c["raw"])
                set_font(r, size=size, bold=bold, italic=italic, color=color)

    def image(self, tok, p=None):
        url = tok["attrs"]["url"]
        path = os.path.normpath(os.path.join(self.base, url))
        if p is None:
            p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
        max_w = self.usable_width_cm()
        max_h = 14.5 if self.landscape else 21.0
        width = max_w
        if h / w * width > max_h:
            width = max_h * w / h
        p.add_run().add_picture(path, width=Cm(width))
        alt = plain(tok.get("children"))
        if alt:
            cap = self.doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = cap.add_run(alt)
            set_font(r, size=9, color=MUTED)

    # ---------- 块 ----------
    def render(self, tokens):
        for tok in tokens:
            self.block(tok)

    def block(self, tok, level=0):
        t = tok["type"]
        if t == "heading":
            lvl = min(tok["attrs"]["level"], 4)
            h = self.doc.add_heading(level=lvl)
            self.inline(h, tok["children"])
        elif t == "paragraph":
            ch = tok["children"]
            if len(ch) == 1 and ch[0]["type"] == "image":
                self.image(ch[0])
            else:
                p = self.doc.add_paragraph()
                self.inline(p, ch)
        elif t == "list":
            self.list(tok, level)
        elif t == "table":
            self.table(tok)
        elif t == "block_code":
            self.code(tok["raw"])
        elif t == "block_quote":
            self.quote(tok)
        elif t == "thematic_break":
            pass
        elif t == "block_html":
            raw = tok.get("raw", "")
            if "landscape" in raw:
                self.switch_orientation(True)
            elif "portrait" in raw:
                self.switch_orientation(False)
            elif "pagebreak" in raw:
                self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def list(self, tok, level):
        ordered = tok["attrs"].get("ordered", False)
        n = tok["attrs"].get("start") or 1
        for item in tok["children"]:
            first = True
            for child in item["children"]:
                ct = child["type"]
                if ct in ("block_text", "paragraph"):
                    p = self.doc.add_paragraph()
                    pf = p.paragraph_format
                    pf.left_indent = Cm(0.75 + 0.7 * level)
                    pf.first_line_indent = Cm(-0.55)
                    pf.space_after = Pt(3)
                    if first:
                        if item["type"] == "task_list_item":
                            marker = "☑ " if item["attrs"].get("checked") else "☐ "
                        else:
                            marker = f"{n}. " if ordered else ("•  " if level == 0 else "–  ")
                        r = p.add_run(marker)
                        set_font(r, color=MUTED if not ordered else INK)
                    else:
                        pf.first_line_indent = Cm(0)
                    self.inline(p, child["children"])
                    first = False
                elif ct == "list":
                    self.list(child, level + 1)
                else:
                    self.block(child, level + 1)
            n += 1
        if level == 0:
            self.doc.paragraphs[-1].paragraph_format.space_after = Pt(8)

    def code(self, raw):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.3)
        p.paragraph_format.line_spacing = 1.15
        shade(p._p.get_or_add_pPr(), CODE_FILL)
        lines = raw.rstrip("\n").split("\n")
        for i, line in enumerate(lines):
            r = p.add_run(line)
            set_font(r, size=8.5, mono=True)
            if i < len(lines) - 1:
                r.add_break()

    def quote(self, tok):
        for child in tok["children"]:
            if child["type"] == "paragraph":
                p = self.doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.5)
                p.paragraph_format.right_indent = Cm(0.2)
                shade(p._p.get_or_add_pPr(), QUOTE_FILL)
                para_border_left(p)
                self.inline(p, child["children"])
            else:
                self.block(child, 1)

    def table(self, tok):
        head = tok["children"][0]
        body = tok["children"][1] if len(tok["children"]) > 1 else {"children": []}
        head_cells = head["children"]
        rows = [r["children"] for r in body["children"]]
        ncol = len(head_cells)
        wide = ncol >= 7
        size = 8 if wide else 9
        # 按内容估列宽
        weights = []
        for i in range(ncol):
            lens = [text_width(plain(head_cells[i]["children"]))] + [
                text_width(plain(r[i]["children"])) for r in rows if i < len(r)]
            longest = max(lens)
            avg = sum(lens) / len(lens)
            weights.append(min(max(4.5, 0.5 * longest + 0.5 * avg, text_width(plain(head_cells[i]["children"])) + 1), 42))
        total = sum(weights)
        usable = self.usable_width_cm()
        widths = [usable * w / total for w in weights]
        table = self.doc.add_table(rows=1 + len(rows), cols=ncol)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        tblpr = table._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), BORDER)
            borders.append(el)
        tblpr.append(borders)
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblpr.append(layout)

        def fill_cell(cell, children, header=False, zebra=False, width=None):
            cell.width = Cm(width)
            tcpr = cell._tc.get_or_add_tcPr()
            mar = OxmlElement("w:tcMar")
            for edge, v in (("top", 50), ("bottom", 50), ("left", 80), ("right", 80)):
                el = OxmlElement(f"w:{edge}")
                el.set(qn("w:w"), str(v))
                el.set(qn("w:type"), "dxa")
                mar.append(el)
            tcpr.append(mar)
            if header:
                shade(tcpr, HEAD_FILL)
            elif zebra:
                shade(tcpr, ZEBRA_FILL)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.2
            # <br> 换行
            segs = [[]]
            for c in children:
                if c["type"] == "inline_html" and c.get("raw", "").lower().startswith("<br"):
                    segs.append([])
                else:
                    segs[-1].append(c)
            for i, seg in enumerate(segs):
                if i:
                    p.add_run().add_break()
                self.inline(p, seg, size=size, bold=True if header else None)

        for i, c in enumerate(head_cells):
            fill_cell(table.rows[0].cells[i], c["children"], header=True, width=widths[i])
        trpr = table.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trpr.append(th)
        for ri, r in enumerate(rows):
            for i in range(ncol):
                ch = r[i]["children"] if i < len(r) else []
                fill_cell(table.rows[ri + 1].cells[i], ch, zebra=(ri % 2 == 1), width=widths[i])
            cs = OxmlElement("w:cantSplit")
            cs.set(qn("w:val"), "true")
            table.rows[ri + 1]._tr.get_or_add_trPr().append(cs)
        gap = self.doc.add_paragraph()
        gap.paragraph_format.space_after = Pt(4)

    # ---------- 封面 ----------
    def cover(self, title, subtitle, meta_lines, toc):
        for _ in range(5):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph()
        r = p.add_run(title)
        set_font(r, size=32, bold=True, color=INK)
        p = self.doc.add_paragraph()
        r = p.add_run(subtitle)
        set_font(r, size=15, color=ACCENT)
        self.doc.add_paragraph()
        for line in meta_lines:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(line)
            set_font(r, size=10.5, color=MUTED)
        for _ in range(3):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph()
        r = p.add_run("目录")
        set_font(r, size=13, bold=True, color=ACCENT)
        for lvl, text in toc:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.left_indent = Cm(0.0 if lvl == 1 else 0.8)
            r = p.add_run(text)
            set_font(r, size=10.5 if lvl == 1 else 9.5, bold=(lvl == 1), color=INK if lvl == 1 else MUTED)
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def main(src, dst):
    with open(src, encoding="utf-8") as f:
        text = f.read()
    md = mistune.create_markdown(renderer="ast", plugins=["table", "strikethrough", "task_lists"])
    tokens = md(text)
    b = Builder(os.path.dirname(os.path.abspath(src)))
    # 第一个一级标题当封面标题；紧跟的引用块当封面说明
    title, subtitle, meta = "小布同学", "总体规划", []
    rest = tokens
    idx = next((i for i, t in enumerate(tokens) if t["type"] == "heading" and t["attrs"]["level"] == 1), None)
    if idx is not None:
        full = plain(tokens[idx]["children"])
        parts = re.split(r"[：:·|｜]", full, maxsplit=1)
        title = parts[0].strip()
        subtitle = parts[1].strip() if len(parts) > 1 else ""
        rest = tokens[idx + 1:]
        j = 0
        while j < len(rest) and rest[j]["type"] == "blank_line":
            j += 1
        if j < len(rest) and rest[j]["type"] == "block_quote":
            for child in rest[j]["children"]:
                if child["type"] == "paragraph":
                    line = []
                    for c in child["children"]:
                        if c["type"] in ("softbreak", "linebreak"):
                            meta.append("".join(line))
                            line = []
                        else:
                            line.append(plain([c]))
                    if line:
                        meta.append("".join(line))
            rest = rest[j + 1:]
    toc = [(t["attrs"]["level"] - 1, plain(t["children"])) for t in rest
           if t["type"] == "heading" and t["attrs"]["level"] in (2,)]
    b.cover(title, subtitle, meta, toc)
    # 文档里 ## 当一级标题用
    for t in rest:
        if t["type"] == "heading":
            t["attrs"]["level"] = max(1, t["attrs"]["level"] - 1)
    b.render(rest)
    b.doc.core_properties.title = f"{title} {subtitle}".strip()
    b.doc.core_properties.author = "Chitu / Tomo"
    b.doc.save(dst)
    print("saved", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

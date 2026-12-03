"""把 docs/delivery/v0.17_ch*.md 六章正文填充进交付文档 Word（第一版合稿）。

用法（仓库根目录）：
    python tools/fill_delivery_docx.py

产出：docs/delivery/VideoMind_交付文档_v0.17.docx（覆盖骨架，样式与分节沿用 make_docx_skeleton.py）。
口径：docs/delivery/排版规范.md §七 合稿施工顺序——本脚本完成「逐章粘贴 + 标题套样式 + 三线表 +
     图注成段」四步；仍需人工完成：题注转 Word「题注」（SEQ 域）、F9 更新目录与图表目录、
     矢量图嵌入（SVG 无法由 python-docx 直接嵌入，脚本留了嵌入位提示）、封面信息表填写。

章节来源（docs/delivery/ 下）：
    v0.17_ch1_项目简介.md / v0.17_ch2_产品定义和使用场景.md / v0.17_ch3_需求分析.md /
    v0.17_ch4_概要设计.md / v0.17_ch5_详细设计.md / v0.17_ch6_小组工作记录.md

解析约定：
    - `# / ## / ### / ####` → Heading 1-4（章标题另起一页由 Heading 1 样式控制）；
    - `表 X-Y …` 紧邻表格 → 表注段落（表上方，Caption 样式）；`> 图 X-Y …` → 图注段落（图下方）；
    - `![…](…png)` 直接嵌入位图（宽度 15 cm）；`![…](…svg)` 或图注内 SVG → 矢量图嵌入位提示段
      （楷体灰色，合稿时替换为真实插图），排版规范 §八禁止用位图冒充结构图，故不降级嵌入；
    - 每章开头的「来源基线」blockquote 与结尾 `---` 后的斜体脚注不进 Word（基线口径集中在合稿说明页）；
    - 第 6 章按文件自身声明跳过「记录模板」段（正式记录写完后删除）与「维护须知」段。

退出码：0 成功；1 章节文件缺失。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_docx_skeleton as sk  # noqa: E402  复用样式函数、分节与三线表机制

ROOT = Path(__file__).resolve().parents[1]
OUT = sk.OUT

CHAPTER_FILES = [
    "v0.17_ch1_项目简介.md",
    "v0.17_ch2_产品定义和使用场景.md",
    "v0.17_ch3_需求分析.md",
    "v0.17_ch4_概要设计.md",
    "v0.17_ch5_详细设计.md",
    "v0.17_ch6_小组工作记录.md",
]

# 矢量图嵌入位：标记段由 tools/update_docx_fields.ps1（Word COM）替换为原生 SVG 内嵌图
# （Word 2016+ 原生支持 SVG，自动生成栅格回退；本脚本不做 PNG 降级，守 CONTRIBUTING §五红线）
EMBED_HINT = "〔SVGEMBED:{path}〕"

INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")
FIG_CAP = re.compile(r"^图\s*\d+-\d+")
TBL_CAP = re.compile(r"^表\s*\d+-\d+")
CAP_NUM = re.compile(r"^(图|表) (\d+)-(\d+) (.*)$")
SVG_IN = re.compile(r"docs/figures/svg/[A-Za-z0-9_.\-]+\.svg")


def clean_heading(text: str) -> str:
    return text.replace("**", "").replace("`", "")


def add_inline(par, text: str, *, size: float, east: str = sk.BODY_EAST, bold: bool = False):
    """把 **加粗** 与 `代码` 渲染成字符级格式，其余原样。"""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = par.add_run(part[2:-2])
            sk.set_run_font(r, east=east, size=size, bold=True)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            r = par.add_run(part[1:-1])
            sk.set_run_font(r, east=east, west="Consolas", size=size)
        else:
            r = par.add_run(part)
            sk.set_run_font(r, east=east, size=size, bold=bold)


def parse_md(path: Path) -> list[tuple[str, str | list[list[str]]]]:
    """解析章节 md 为块序列：(kind, payload)。

    kind ∈ h1/h2/h3/h4/para/list/quote/cap_fig/cap_tbl/table/img/hr/ital_note。
    第 6 章的「记录模板」与「维护须知」两段按文件自身声明跳过。
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    skip_until: str | None = None
    if path.name.endswith("ch6_小组工作记录.md"):
        skip_until = None
    blocks: list[tuple[str, str | list[list[str]]]] = []
    skipping_tpl = False
    skipping_tail = False
    in_intro = False              # h1 与首个 h2/h3 之间为章首基线注：跳过
    i = 0
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if skip_until is not None and stripped.startswith("### 记录模板"):
            skipping_tpl = True
        if skipping_tpl:
            if stripped.startswith("### 归档区"):
                skipping_tpl = False    # 不消费当前行，走正常流程
            else:
                i += 1
                continue
        if stripped.startswith("### 附：本文件维护须知"):
            skipping_tail = True
        if skipping_tail:
            break
        if not stripped:
            i += 1
            continue
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            text = stripped.lstrip("#").strip()
            if level == 1:
                in_intro = True
            else:
                in_intro = False
            blocks.append((f"h{min(level, 4)}", text))
            i += 1
            continue
        if in_intro:
            i += 1                     # 章首「来源基线」注与分隔线：不进 Word
            continue
        if stripped.startswith(">"):
            content = stripped.lstrip(">").strip()
            if not content:
                i += 1
                continue
            if FIG_CAP.match(content):
                # blockquote 形式的图注（图注在图下方）；表注一律是表格上方的普通段，
                # `> 表 X-Y …` 是对表格的引述注，不是表注——不能进 SEQ 编号
                blocks.append(("cap_fig", content))
            else:
                blocks.append(("quote", content))
            i += 1
            continue
        if stripped.startswith("|"):
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows))
            continue
        if stripped.startswith("!["):
            m = re.match(r"!\[.*?\]\((.+?)\)", stripped)
            blocks.append(("img", m.group(1) if m else ""))
            i += 1
            continue
        if stripped == "---":
            blocks.append(("hr", ""))
            i += 1
            continue
        if re.fullmatch(r"\*[^*].*\*", stripped):
            blocks.append(("ital_note", stripped.strip("*")))
            i += 1
            continue
        if TBL_CAP.match(stripped):
            nxt = next((ln.strip() for ln in lines[i + 1:] if ln.strip()), "")
            if nxt.startswith("|"):
                blocks.append(("cap_tbl", stripped))
                i += 1
                continue
        if re.match(r"^(?:\d+\.|[-*])\s", stripped):
            blocks.append(("list", stripped))
        else:
            blocks.append(("para", stripped))
        i += 1
    return blocks


class Renderer:
    def __init__(self, doc: Document):
        self.doc = doc
        self.last_hinted_svg = ""
        self.pending_png = False

    def _body(self, text: str, *, indent: bool = True, size: float = 12):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(24) if indent else Pt(0)
        add_inline(p, text, size=size)
        return p

    def _caption(self, text: str):
        """图注/表注 → Word 题注：`图 4-` + SEQ 域（按 Heading 1 分章重起）+ 图名。

        「待补」图不计入 SEQ 编号（图未插入，编号不占位）；其余编号由域在
        Word 更新时自动续算，缓存文本写 md 中的现值保证打开即显示正确。
        """
        p = self.doc.add_paragraph(style="Caption")
        p.paragraph_format.first_line_indent = Pt(0)
        m = CAP_NUM.match(text)
        if m and "待补" not in text:
            label, ch, seq, rest = m.group(1), m.group(2), m.group(3), m.group(4)
            r = p.add_run(f"{label} {ch}-")
            sk.set_run_font(r, size=10.5)
            sk.add_field(p, f"SEQ {label} \\* ARABIC \\s 1", seq)
            add_inline(p, " " + rest, size=10.5)
        else:
            add_inline(p, text, size=10.5)
        return p

    def _hint(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        r = p.add_run(text)
        sk.set_run_font(r, east="楷体", size=10.5)
        sk._paint(r, "808080")
        return p

    def table(self, rows: list[list[str]]):
        ncols = max(len(r) for r in rows)
        t = self.doc.add_table(rows=len(rows), cols=ncols)
        for ri, row in enumerate(rows):
            for ci in range(ncols):
                cell = t.rows[ri].cells[ci]
                text = row[ci] if ci < len(row) else ""
                para = cell.paragraphs[0]
                para.paragraph_format.first_line_indent = Pt(0)
                para.paragraph_format.line_spacing = 1.0
                para.paragraph_format.space_before = Pt(1)
                para.paragraph_format.space_after = Pt(1)
                if ri == 0:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    add_inline(para, text.replace("**", ""), size=10.5, bold=True)
                else:
                    add_inline(para, text, size=10.5)
        sk.style_three_line(t)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(6)

    def render(self, blocks):
        i = 0
        while i < len(blocks):
            kind, payload = blocks[i]
            if kind == "h1":
                h = self.doc.add_heading(clean_heading(payload), level=1)
                h.paragraph_format.page_break_before = False   # 紧跟分节符，不再分页
                self._chapter_start = True
            elif kind in ("h2", "h3", "h4"):
                self.doc.add_heading(clean_heading(payload), level=int(kind[1]))
            elif kind == "para":
                self._body(payload)
            elif kind == "list":
                self._body(payload, indent=False)
            elif kind == "quote":
                p = self.doc.add_paragraph()
                p.paragraph_format.first_line_indent = Pt(0)
                p.paragraph_format.left_indent = Pt(12)
                add_inline(p, payload, size=10.5)
            elif kind == "cap_fig":
                svg = SVG_IN.search(payload)
                if svg and svg.group(0) != self.last_hinted_svg:
                    self._hint(EMBED_HINT.format(path=svg.group(0)))
                    self.last_hinted_svg = svg.group(0)
                self._caption(payload)
            elif kind == "cap_tbl":
                self._caption(payload)
            elif kind == "table":
                self.table(payload)
            elif kind == "img":
                src = Path(payload)
                if src.suffix.lower() == ".png" and (ROOT / src).is_file():
                    self.doc.add_picture(str(ROOT / src), width=Cm(15))
                    self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif src.suffix.lower() == ".svg":
                    rel = f"docs/figures/svg/{src.name}" if "figures" in payload else payload
                    self._hint(EMBED_HINT.format(path=rel))
                    self.last_hinted_svg = rel
            elif kind == "ital_note":
                p = self.doc.add_paragraph()
                p.paragraph_format.first_line_indent = Pt(0)
                r = p.add_run(payload)
                sk.set_run_font(r, east=sk.BODY_EAST, size=10.5)
                r.font.italic = True
            # hr：小节分隔，渲染为留白
            i += 1


def build() -> Path:
    doc = Document()
    _build_styles(doc)
    _build_front_matter(doc)

    missing = [f for f in CHAPTER_FILES if not (ROOT / "docs" / "delivery" / f).is_file()]
    if missing:
        print("[FAIL] 章节文件缺失：", "、".join(missing))
        sys.exit(1)

    renderer = Renderer(doc)
    for name in CHAPTER_FILES:
        blocks = parse_md(ROOT / "docs" / "delivery" / name)
        renderer.render(blocks)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    return OUT


def _build_styles(doc: Document):
    """与 make_docx_skeleton.build() 的样式段保持一致。"""
    normal = doc.styles["Normal"]
    sk.style_font(normal, east=sk.BODY_EAST, west=sk.WEST, size=12)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(24)

    specs = {
        "Heading 1": dict(east=sk.HEAD_EAST, west=sk.WEST, size=16, bold=True,
                          align=WD_ALIGN_PARAGRAPH.CENTER, before=24, after=18, page_break=True),
        "Heading 2": dict(east=sk.HEAD_EAST, west=sk.WEST, size=14, bold=True,
                          align=WD_ALIGN_PARAGRAPH.LEFT, before=12, after=6, page_break=False),
        "Heading 3": dict(east=sk.HEAD_EAST, west=sk.WEST, size=12, bold=True,
                          align=WD_ALIGN_PARAGRAPH.LEFT, before=6, after=3, page_break=False),
    }
    for name, s in specs.items():
        st = doc.styles[name]
        sk.style_font(st, east=s["east"], west=s["west"], size=s["size"], bold=s["bold"])
        p = st.paragraph_format
        p.alignment = s["align"]
        p.space_before = Pt(s["before"])
        p.space_after = Pt(s["after"])
        p.line_spacing = 1.5
        p.first_line_indent = Pt(0)
        p.keep_with_next = True
        if s["page_break"]:
            p.page_break_before = True
        st.element.get_or_add_pPr()
        rpr = st.element.get_or_add_rPr()
        rfonts = rpr.find(sk.qn("w:rFonts"))
        if rfonts is None:
            rfonts = sk.OxmlElement("w:rFonts")
            rpr.append(rfonts)
        rfonts.set(sk.qn("w:eastAsia"), s["east"])

    cap = doc.styles["Caption"]
    sk.style_font(cap, east=sk.BODY_EAST, west=sk.WEST, size=10.5)
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(3)
    cap.paragraph_format.space_after = Pt(6)
    cap.paragraph_format.line_spacing = 1.0
    cap.paragraph_format.first_line_indent = Pt(0)

    h4 = doc.styles["Heading 4"]
    sk.style_font(h4, east=sk.HEAD_EAST, west=sk.WEST, size=12, bold=True)
    h4.paragraph_format.first_line_indent = Pt(0)


def _build_front_matter(doc: Document):
    """封面 / 目录 / 图表目录 / 正文分节——结构与骨架一致（排版规范 §六）。"""
    from docx.enum.section import WD_SECTION

    sec = doc.sections[0]
    sk.config_section(sec)
    sk.clear_header_footer(sec)
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("软件工程课程项目"), east=sk.BODY_EAST, size=16)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.space_after = Pt(24)
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("VideoMind 视析"), east=sk.HEAD_EAST, size=42, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("可溯源的教学视频知识库系统"), east=sk.HEAD_EAST, size=28, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("软件工程课程项目 · 交付文档 v0.17"), east=sk.BODY_EAST, size=16)
    for _ in range(2):
        doc.add_paragraph()

    info = doc.add_table(rows=5, cols=2)
    info.autofit = False
    info_rows = [
        ("组　　号", "（待填）"),
        ("小组成员", "程夏　杨子力　张镕韬　罗凡天（学号待填）"),
        ("角色分工", "需求与统筹 / 原型与界面 / UML 与建模 / 后端与数据"),
        ("指导教师", "（待填）"),
        ("完成日期", "2026 年 12 月"),
    ]
    col_w = (Cm(3.6), Cm(11.4))
    for i, (k, v) in enumerate(info_rows):
        c0, c1 = info.rows[i].cells
        for cell, txt, bold, w in ((c0, k, True, col_w[0]), (c1, v, False, col_w[1])):
            cell.width = w
            para = cell.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.space_before = Pt(2)
            para.paragraph_format.space_after = Pt(2)
            sk.set_run_font(para.add_run(txt), size=10.5, bold=bold)
    for ci, w in enumerate(col_w):
        info.columns[ci].width = w
        for cell in info.columns[ci].cells:
            cell.width = w
    tblPr = info._tbl.tblPr
    layout = sk.OxmlElement("w:tblLayout")
    layout.set(sk.qn("w:type"), "fixed")
    tblPr.insert_element_before(
        layout, "w:tblCellMar", "w:tblLook", "w:tblCaption", "w:tblDescription"
    )
    sk.style_three_line(info)

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sk.config_section(sec)
    sk.clear_header_footer(sec)
    sk.set_page_numbering(sec, fmt="upperRoman", start=1)
    sk.add_footer_page_number(sec)

    _build_change_log(doc)

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sk.config_section(sec)
    sk.clear_header_footer(sec)
    sk.set_page_numbering(sec, fmt="upperRoman")
    sk.add_footer_page_number(sec)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("目　录"), east=sk.HEAD_EAST, size=16, bold=True)
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.5
    sk.add_field(p, 'TOC \\o "1-3" \\h \\z \\u', "（按 F9 生成目录）")

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sk.config_section(sec)
    sk.clear_header_footer(sec)
    sk.set_page_numbering(sec, fmt="upperRoman")
    sk.add_footer_page_number(sec)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("图表目录"), east=sk.HEAD_EAST, size=16, bold=True)
    for label, instr in (
        ("一、插图目录", 'TOC \\h \\z \\c "图"'),
        ("二、表格目录", 'TOC \\h \\z \\c "表"'),
    ):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = Pt(0)
        sk.set_run_font(p.add_run(label), east=sk.HEAD_EAST, size=14, bold=True)
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        sk.add_field(p, instr, "（题注建好后按 F9 生成）")

    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sk.config_section(sec)
    sk.clear_header_footer(sec)
    sk.set_page_numbering(sec, fmt="decimal", start=1)
    sk.add_header(sec)
    sk.add_footer_page_number(sec)


def _build_change_log(doc: Document):
    """变更记录页（成绩单要求：作者不合注，逐版本逐人署名）。"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("变更记录"), east=sk.HEAD_EAST, size=16, bold=True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.first_line_indent = Pt(0)
    sk.set_run_font(p.add_run("（作者不合注，工作重合部分用版本迭代区分）"), size=9)

    rows = [
        ("日期", "版本", "变更说明", "作者"),
        ("2026-11-05", "v0.1", "初始化仓库与协作基座（README / CONTRIBUTING / CHANGELOG / 分支保护）", "程夏"),
        ("2026-11-05", "v0.2", "新增产品定义、交付与排期、分工与任务卡；冻结选题与范围", "程夏"),
        ("2026-11-05", "v0.6", "需求章 v0.5：用户画像、用例清单、F1–F5 用例", "程夏"),
        ("2026-11-06", "v0.9", "界面重设计：信息架构重组与视觉统一", "杨子力"),
        ("2026-11-07", "v0.10", "「时间码即溯源」视觉系统精修", "程夏"),
        ("2026-11-13", "v0.13", "检索体验、暗色主题与长列表性能", "程夏"),
        ("2026-11-14", "v0.16", "可达性全量扫描、图表暗色适配、转写档位实测", "程夏"),
        ("2026-11-15", "v0.8.1", "解析管线段 UML 建模与链路走读核对", "张镕韬"),
        ("2026-11-19", "v0.17-A", "12 页高保真原型、页 4 可点击、2x 界面图导出", "杨子力"),
        ("2026-11-23", "v0.17-C", "类图 / ER 图 / 部署图、数据字典、可行性章与详细设计章", "罗凡天"),
        ("2026-12-01", "v0.17-B", "数据流图、时序图 A/B、状态图与泳道图（PowerDesigner 导出）", "张镕韬"),
        ("2026-12-03", "v0.17", "按作业成绩单结构重排六章、压缩正文、统一排版与附录工作记录", "程夏"),
        ("2026-12-03", "v0.17-D", "结构图换为 PowerDesigner 导出件并清理非 PD 图源", "张镕韬"),
    ]
    ncols = len(rows[0])
    t = doc.add_table(rows=len(rows), cols=ncols)
    widths = (Cm(3.0), Cm(2.2), Cm(8.0), Cm(2.3))
    for ri, row in enumerate(rows):
        for ci, text in enumerate(row):
            cell = t.rows[ri].cells[ci]
            cell.width = widths[ci]
            para = cell.paragraphs[0]
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.space_before = Pt(1)
            para.paragraph_format.space_after = Pt(1)
            if ri == 0:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                sk.set_run_font(para.add_run(text), size=10.5, bold=True)
            else:
                sk.set_run_font(para.add_run(text), size=10.5)
    for ci, w in enumerate(widths):
        t.columns[ci].width = w
        for cell in t.columns[ci].cells:
            cell.width = w
    sk.style_three_line(t)




if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    path = build()
    print(f"saved: {path}")
    print(f"size: {path.stat().st_size} bytes")
    sys.exit(0)

# -*- coding: utf-8 -*-
"""把交付文档里的结构图替换为 PowerDesigner 导出图（按图注里的 svg 文件名定位，不依赖 rId 顺序）。

用法（仓库根目录）：python tools/swap_pd_figures.py
- 备份原 docx 到 .dsh/backup/；
- 同步替换 PNG 回退图与 Word 原生 SVG 部件；
- 显示尺寸按新图长宽比重算：宽 15cm，超 18cm 高则按高缩。
"""
import sys, io, os, shutil, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from docx import Document
from docx.shared import Emu
from docx.oxml.ns import qn
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX = os.path.join(ROOT, "docs", "delivery", "VideoMind_交付文档_v0.17.docx")
FIG = os.path.join(ROOT, "docs", "figures", "修改")

# 目标 svg 文件名 -> (PD 导出 PNG, PD 导出 SVG)
TARGETS = {
    "fig1-usecase.svg":            (r"图1-用例图\fig1-usecase.png",              r"图1-用例图\fig1-usecase.svg"),
    "fig2-dataflow-context.svg":   (r"图2-数据流图\图2-0-上下文图-PD导出.png",      r"图2-数据流图\图2-0-上下文图-PD导出.svg"),
    "fig2-dataflow-level1.svg":    (r"图2-数据流图\图2-1-1层分解-PD导出.png",       r"图2-数据流图\图2-1-1层分解-PD导出.svg"),
    "fig3-sequence-task-submit.svg": (r"图3-时序图A\图3-时序图A-PD导出.png",        r"图3-时序图A\图3-时序图A-PD导出.svg"),
    "fig4-sequence-note.svg":      (r"图4-时序图B\图4-时序图B-PD导出.png",          r"图4-时序图B\图4-时序图B-PD导出.svg"),
    "fig7-state-machine.svg":      (r"图7-状态图\图7-状态图-PD导出.png",            r"图7-状态图\图7-状态图-PD导出.svg"),
}

EMU_PER_CM = 360000
MAX_W_CM = 15.0
MAX_H_CM = 18.0
ASVG = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
R_EMBED = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"


def backup() -> str:
    bdir = os.path.join(ROOT, ".dsh", "backup")
    os.makedirs(bdir, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = os.path.join(bdir, f"VideoMind_交付文档_v0.17-{stamp}.docx")
    shutil.copy2(DOCX, dst)
    return dst


def locate_shapes(doc):
    """按图注里出现的 svg 文件名，把 inline shape 映射到目标名。"""
    paras = doc.paragraphs
    found = {}
    for i, para in enumerate(paras):
        blips = para._p.findall(".//" + qn("a:blip"))
        if not blips:
            continue
        rid = blips[0].get(qn("r:embed"))
        for j in range(i + 1, min(i + 5, len(paras))):
            text = paras[j].text
            if not text.strip():
                continue
            for name in TARGETS:
                if f"docs/figures/svg/{name}" in text:
                    found[name] = rid
            break
    return found


def fit(w_px, h_px):
    w, h = MAX_W_CM, MAX_W_CM * h_px / w_px
    if h > MAX_H_CM:
        h, w = MAX_H_CM, MAX_H_CM * w_px / h_px
    return w, h


def main():
    print("backup:", backup())
    doc = Document(DOCX)
    shapes = {s._inline.graphic.graphicData.pic.blipFill.blip.embed: s for s in doc.inline_shapes}
    mapping = locate_shapes(doc)
    print("mapping:", mapping)
    missing = [n for n in TARGETS if n not in mapping]
    if missing:
        print("[FAIL] 未定位到图注：", missing)
        sys.exit(1)

    for name, (png_rel, svg_rel) in TARGETS.items():
        rid = mapping[name]
        shp = shapes[rid]
        png_abs, svg_abs = os.path.join(FIG, png_rel), os.path.join(FIG, svg_rel)
        for f in (png_abs, svg_abs):
            if not os.path.isfile(f):
                print("[FAIL] 源文件缺失:", f); sys.exit(1)

        doc.part.related_parts[rid]._blob = open(png_abs, "rb").read()
        svg_el = shp._inline.find(".//{%s}svgBlip" % ASVG)
        svg_rid = svg_el.get(R_EMBED) if svg_el is not None else None
        if svg_rid:
            doc.part.related_parts[svg_rid]._blob = open(svg_abs, "rb").read()

        with Image.open(png_abs) as im:
            w_px, h_px = im.size
        w_cm, h_cm = fit(w_px, h_px)
        cx, cy = int(round(w_cm * EMU_PER_CM)), int(round(h_cm * EMU_PER_CM))
        shp.width, shp.height = Emu(cx), Emu(cy)
        ext = shp._inline.graphic.graphicData.pic.spPr.find(qn("a:ext"))
        if ext is not None:
            ext.set("cx", str(cx)); ext.set("cy", str(cy))
        print(f"[OK] {name:32s} {rid:7s} svg={svg_rid} -> {w_cm:.2f} x {h_cm:.2f} cm")

    doc.save(DOCX)
    print("saved:", DOCX, os.path.getsize(DOCX), "bytes")


if __name__ == "__main__":
    main()

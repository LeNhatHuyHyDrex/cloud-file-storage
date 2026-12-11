"""Sinh slide thuyet trinh Nimbus Drive (ban Tieng Viet va Tieng Anh) bang python-pptx.

Chay:  python build_slides.py        -> Slide_NimbusDrive_VI.pptx (VI) + Slide_NimbusDrive_EN.pptx (EN)
"""
import copy
import os

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

import slide_assets as A

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FIG = os.path.join(HERE, "figures")
SHOT = os.path.join(ROOT, "docs", "screenshots")
LOGO = os.path.join(HERE, "Logo_trường_Đại_học_Công_nghệ_thông_tin_và_Truyền_thông_Việt_-_Hàn,_Đại_học_Đà_Nẵng.svg.png")
LOGO_AR = 960 / 491

# ------------------------------------------------------------------ bang mau (lay tu logo VKU + ten "Nimbus")
def rgb(h):
    return RGBColor.from_string(h)


NAVY = rgb("1B2F55")       # tieu de, chu dam
BLUE = rgb("34558F")       # mau chu dao (xanh VKU)
SKY = rgb("6F96CC")
ORANGE = rgb("F08C1A")     # diem nhan (cam VKU) - chi dung cho hinh khoi
ORANGE_T = rgb("B8640A")   # cam dam cho chu tren nen sang
RED = rgb("C8202F")
INK = rgb("22304A")
MUTED = rgb("5D6B82")
WHITE = rgb("FFFFFF")
TINT = rgb("EAF0F8")
ROW = rgb("F3F6FB")
LINE = rgb("D5DFEC")
PEACH = rgb("FFF3E3")
ROSE = rgb("FBECEC")
HEAD, BODY = "Cambria", "Calibri"
W, H = 13.333, 7.5

LANG = "vi"


def T(vi, en):
    return vi if LANG == "vi" else en


TEAM = {
    "huy": ("Lê Nhật Huy", "23IT102", "LH", BLUE),
    "khanh": ("Huỳnh Quốc Khánh", "[MSSV]", "QK", NAVY),
    "hung": ("Nguyễn Văn Hùng", "[MSSV]", "VH", ORANGE),
}

ICON = dict(cloud="E753", upload="E898", download="E896", share="E72D", lock="E72E", shield="EA18", folder="E8B7",
            doc="E8A5", people="E716", person="E77B", gear="E713", link="E71B", search="E721", eye="E890", star="E734",
            pulse="E9D9", db="EE94", server="E968", network="EBD2", key="E8D7", gears="E9F5", code="E943", warn="E7BA",
            history="E81C", box="F158", sync="E895", monitor="E7F4", check="E930", list="F0E3", chart="E9D2",
            info="E946", archive="E7B8", drive="EDA2", sliders="E9E9", ext="E8A7", tag="E8EC", puzzle="EA86",
            arrow="E72A", bolt="E945", globe="E774", clock="E823", target="E7C1")

# ------------------------------------------------------------------ tien ich ve
state = {}


def _rgbt(c):
    return (c[0], c[1], c[2])


def shadow(shape, blur=10, dist=3, alpha=14):
    spPr = shape._element.spPr
    for e in spPr.findall(qn("a:effectLst")):
        spPr.remove(e)
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    sh = etree.SubElement(eff, qn("a:outerShdw"), blurRad=str(Pt(blur)), dist=str(Pt(dist)), dir="5400000",
                          algn="t", rotWithShape="0")
    c = etree.SubElement(sh, qn("a:srgbClr"), val="1B2F55")
    etree.SubElement(c, qn("a:alpha"), val=str(alpha * 1000))


def no_shadow(shape):
    spPr = shape._element.spPr
    if spPr.find(qn("a:effectLst")) is None:
        etree.SubElement(spPr, qn("a:effectLst"))


def _runs(p, line, size, color, bold, italic=False, font=BODY, hl=None, spacing=None):
    parts = line.split("**")
    for k, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run()
        r.text = part
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold or k % 2 == 1
        r.font.italic = italic
        r.font.color.rgb = (hl if (hl is not None and k % 2 == 1) else color)
        if spacing:
            r._r.get_or_add_rPr().set("spc", str(int(spacing * 100)))


def text(slide, x, y, w, h, s, size=15, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         italic=False, font=BODY, hl=None, spacing=None, line_gap=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = s if isinstance(s, list) else [s]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if line_gap:
            p.space_after = Pt(line_gap)
        _runs(p, line, size, color, bold, italic, font, hl, spacing)
    return tb


def bullets(slide, x, y, w, h, items, size=15, color=INK, gap=9, bullet_color="F08C1A", hl=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Emu(Inches(0.26))))
        pPr.set("indent", str(-Emu(Inches(0.26))))
        bu = etree.SubElement(pPr, qn("a:buClr"))
        etree.SubElement(bu, qn("a:srgbClr"), val=bullet_color)
        etree.SubElement(pPr, qn("a:buFont"), typeface="Arial")
        etree.SubElement(pPr, qn("a:buChar"), char="•")
        _runs(p, it, size, color, False, hl=hl)
    return tb


def box(slide, x, y, w, h, fill=WHITE, radius=0.07, line=None, shade=True, shape=None):
    shp = slide.shapes.add_shape(shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE),
                                 Inches(x), Inches(y), Inches(w), Inches(h))
    if radius and shape is None:
        shp.adjustments[0] = min(radius / min(w, h), 0.5)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    else:
        shp.line.fill.background()
    if shade:
        shadow(shp)
    else:
        no_shadow(shp)
    shp.text_frame.text = ""
    return shp


def circle(slide, x, y, d, fill, label="", size=14, color=WHITE, font=BODY):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    no_shadow(c)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    if label:
        _runs(p, label, size, color, True, font=font)
    return c


def icon(slide, name, x, y, d, bg=BLUE, fg=WHITE, ratio=0.52):
    if bg is not None:
        circle(slide, x, y, d, bg)
    p = A.icon(ICON[name], _rgbt(fg))
    s = d * ratio
    slide.shapes.add_picture(p, Inches(x + (d - s) / 2), Inches(y + (d - s) / 2), Inches(s), Inches(s))


def tile(slide, x, y, d, fill, label, size=16, color=WHITE):
    """O vuong bo goc danh so - mo-tip lay tu luoi o trong logo VKU."""
    t = box(slide, x, y, d, d, fill, radius=d * 0.2, shade=False)
    tf = t.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _runs(p, label, size, color, True, font=HEAD)
    return t


def chip(slide, x, y, w, label, fill=TINT, color=BLUE, size=12, h=0.34):
    c = box(slide, x, y, w, h, fill, radius=h / 2, shade=False)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _runs(p, label, size, color, True)
    return c


def _fit(path, x, y, w, h):
    im = Image.open(path)
    ar = im.width / im.height
    if w and h:
        if w / h > ar:
            w2 = h * ar
            x += (w - w2) / 2
            w = w2
        else:
            h2 = w / ar
            y += (h - h2) / 2
            h = h2
    elif w:
        h = w / ar
    else:
        w = h * ar
    return x, y, w, h


def shot(slide, path, x, y, w=None, h=None, shade=True):
    x, y, w, h = _fit(path, x, y, w, h)
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    pic.line.color.rgb = LINE
    pic.line.width = Pt(0.75)
    if shade:
        shadow(pic, blur=14, dist=4, alpha=18)
    return x, y, w, h


def figure(slide, path, x, y, w, h, pad=0.18):
    box(slide, x, y, w, h, WHITE, radius=0.08)
    fx, fy, fw, fh = _fit(path, x + pad, y + pad, w - 2 * pad, h - 2 * pad)
    slide.shapes.add_picture(path, Inches(fx), Inches(fy), Inches(fw), Inches(fh))


def logo(slide, x=None, y=0.4, h=0.52, card=False):
    w = h * LOGO_AR
    x = W - 0.6 - w if x is None else x
    if card:
        box(slide, x - 0.14, y - 0.1, w + 0.28, h + 0.2, WHITE, radius=0.1)
    slide.shapes.add_picture(LOGO, Inches(x), Inches(y), Inches(w), Inches(h))


def bg(slide, kind):
    slide.shapes.add_picture(state["bg"][kind], 0, 0, Inches(W), Inches(H))


def notes(slide, vi, en):
    slide.notes_slide.notes_text_frame.text = T(vi, en)


def new_slide(kind):
    s = state["prs"].slides.add_slide(state["prs"].slide_layouts[6])
    bg(s, kind)
    state["n"] += 1
    return s


def content(title, kicker=None):
    s = new_slide("content")
    sec, who = state.get("section", ("", None))
    text(s, 0.6, 0.42, 10.5, 0.3, (kicker or sec).upper(), 12, ORANGE_T, True, spacing=1.2)
    text(s, 0.6, 0.7, 10.7, 0.75, title, 28, NAVY, True, font=HEAD, anchor=MSO_ANCHOR.TOP)
    logo(s)
    # footer: khong dung thanh mau, chi chu nho
    text(s, 0.6, 7.02, 6.5, 0.28, "Nimbus Drive  ·  " + T("Đồ án Điện toán đám mây", "Cloud Computing Project"), 10, MUTED)
    if who:
        text(s, 6.4, 7.02, 5.2, 0.28, T("Trình bày: ", "Presenter: ") + TEAM[who][0], 10, MUTED, align=PP_ALIGN.RIGHT)
    text(s, 11.9, 7.0, 0.83, 0.3, f"{state['n']:02d}", 11, BLUE, True, align=PP_ALIGN.RIGHT, font=HEAD)
    return s


def section(num, title, topics, who):
    """Ban rut gon: khong tao trang chia phan, chi dat ten phan + nguoi trinh bay cho footer."""
    state["section"] = (title, who)


def grid(slide, x, y, widths, header, rows, size=14, row_h=0.6, head_h=0.52, first_bold=True, hl_col=None):
    total = sum(widths)
    back = box(slide, x, y, total, head_h + row_h * len(rows), WHITE, radius=0.06)
    hd = box(slide, x, y, total, head_h, BLUE, radius=0.06, shade=False)
    cx = x
    for wd, hdr in zip(widths, header):
        text(slide, cx + 0.18, y, wd - 0.3, head_h, hdr, size, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
        cx += wd
    for i, row in enumerate(rows):
        ry = y + head_h + i * row_h
        if i % 2 == 1:
            box(slide, x, ry, total, row_h, ROW, radius=0, shade=False)
        cx = x
        for j, (wd, cell) in enumerate(zip(widths, row)):
            col = NAVY if (j == 0 and first_bold) else (BLUE if j == hl_col else INK)
            text(slide, cx + 0.18, ry, wd - 0.3, row_h, cell, size if j == 0 else size - 0.5, col,
                 bold=(j == 0 and first_bold) or j == hl_col, anchor=MSO_ANCHOR.MIDDLE)
            cx += wd


def callout(slide, x, y, w, h, msg, ic="info", fill=PEACH, icol=ORANGE, size=15, color=INK):
    box(slide, x, y, w, h, fill, radius=0.1, shade=False)
    d = min(0.5, h - 0.2)
    icon(slide, ic, x + 0.22, y + (h - d) / 2, d, icol)
    text(slide, x + 0.22 + d + 0.22, y, w - d - 0.7, h, msg, size, color, anchor=MSO_ANCHOR.MIDDLE, hl=NAVY)


def icon_rows(slide, items, x, y, w, step, d=0.62, tsize=17, dsize=14, colors=None):
    colors = colors or [BLUE]
    for i, (ic, t, desc) in enumerate(items):
        yy = y + i * step
        icon(slide, ic, x, yy, d, colors[i % len(colors)])
        text(slide, x + d + 0.25, yy - 0.02, w - d - 0.25, 0.38, t, tsize, NAVY, True)
        text(slide, x + d + 0.25, yy + 0.36, w - d - 0.25, step - 0.4, desc, dsize, MUTED)


def cards(slide, items, cols, x0=0.6, y0=1.7, cw=2.88, ch=2.2, gx=0.2, gy=0.25, tsize=17, dsize=14, colors=None):
    colors = colors or [BLUE, NAVY, ORANGE, SKY]
    for i, (ic, t, d) in enumerate(items):
        c, r = i % cols, i // cols
        x, y = x0 + c * (cw + gx), y0 + r * (ch + gy)
        box(slide, x, y, cw, ch, WHITE)
        icon(slide, ic, x + 0.25, y + 0.25, 0.58, colors[c % len(colors)])
        text(slide, x + 0.25, y + 0.98, cw - 0.45, 0.4, t, tsize, NAVY, True)
        text(slide, x + 0.25, y + 1.4, cw - 0.45, ch - 1.5, d, dsize, MUTED)


def stat(slide, x, y, w, h, num, label, color=BLUE, nsize=40):
    box(slide, x, y, w, h, WHITE)
    text(slide, x, y + 0.15, w, h * 0.55, num, nsize, color, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, font=HEAD)
    text(slide, x + 0.15, y + h * 0.62, w - 0.3, h * 0.35, label, 13.5, MUTED, align=PP_ALIGN.CENTER)


def code_panel(slide, x, y, w, h, lines, size=13):
    box(slide, x, y, w, h, NAVY, radius=0.1)
    for k, c in enumerate(["F26B6B", "F6B25E", "7CC48B"]):
        circle(slide, x + 0.25 + k * 0.22, y + 0.2, 0.12, rgb(c))
    tb = text(slide, x + 0.3, y + 0.5, w - 0.5, h - 0.6, lines, size, rgb("DCE5F2"))
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(3)
        for r in p.runs:
            r.font.name = "Consolas"
            if r.text.lstrip().startswith("#"):
                r.font.color.rgb = rgb("8FA6C8")
    return tb


# ================================================================== noi dung
def build_deck():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    state.update(prs=prs, n=0, bg=A.build())
    state.pop("section", None)

    # ------------------------------------------------------------ 1. Trang bia
    s = new_slide("title")
    logo(s, x=0.6, y=0.5, h=0.78)
    text(s, 2.3, 0.5, 5.6, 0.78, [T("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN", "VIETNAM – KOREA UNIVERSITY OF INFORMATION"),
                                  T("VÀ TRUYỀN THÔNG VIỆT – HÀN", "AND COMMUNICATION TECHNOLOGY"),
                                  T("Đại học Đà Nẵng", "The University of Danang")],
         12, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
    s.shapes[-1].text_frame.paragraphs[2].runs[0].font.bold = False
    s.shapes[-1].text_frame.paragraphs[2].runs[0].font.color.rgb = MUTED
    text(s, 0.6, 2.05, 6.4, 0.35, T("ĐỒ ÁN MÔN HỌC  ·  ĐIỆN TOÁN ĐÁM MÂY", "COURSE PROJECT  ·  CLOUD COMPUTING"), 13, ORANGE_T, True, spacing=1.5)
    text(s, 0.6, 2.4, 6.6, 1.0, "Nimbus Drive", 58, NAVY, True, font=HEAD)
    text(s, 0.6, 3.5, 6.3, 1.0, T("Nền tảng lưu trữ file đám mây trên kiến trúc tương thích Amazon S3, tích hợp CI/CD tự động",
                                  "A cloud file storage platform on an Amazon S3-compatible architecture with an automated CI/CD pipeline"),
         19, BLUE)
    text(s, 0.6, 4.85, 2.7, 0.3, T("GIẢNG VIÊN HƯỚNG DẪN", "SUPERVISOR"), 10.5, MUTED, True, spacing=1)
    text(s, 0.6, 5.15, 2.7, 0.35, T("TS. Hoàng Hữu Đức", "Dr. Hoàng Hữu Đức"), 15, NAVY, True)
    text(s, 0.6, 5.65, 2.7, 0.3, T("THỜI GIAN", "DATE"), 10.5, MUTED, True, spacing=1)
    text(s, 0.6, 5.95, 2.7, 0.35, T("Đà Nẵng, 11/2026", "Da Nang, Nov 2026"), 15, NAVY, True)
    text(s, 3.5, 4.85, 3.6, 0.3, T("NHÓM THỰC HIỆN  ·  LỚP 23SE2", "TEAM  ·  CLASS 23SE2"), 10.5, MUTED, True, spacing=1)
    text(s, 3.5, 5.15, 3.6, 1.2, [TEAM[k][0] for k in ("huy", "khanh", "hung")], 15, NAVY, True, line_gap=3)
    shot(s, os.path.join(SHOT, "02-dashboard-grid.png"), 7.15, 1.75, w=5.4)
    shot(s, os.path.join(SHOT, "12-mobile.png"), 11.6, 3.55, h=2.6)
    notes(s, "Kính chào thầy và các bạn. Nhóm em xin trình bày đồ án Nimbus Drive – nền tảng lưu trữ file trên cloud, xây dựng bằng Spring Boot, "
             "lưu file trên object storage chuẩn Amazon S3, đóng gói bằng Docker và triển khai tự động bằng CI/CD.",
          "Good morning. Our team presents Nimbus Drive – a cloud file storage platform built with Spring Boot, storing files on "
          "Amazon S3-compatible object storage, packaged with Docker and deployed automatically through CI/CD.")

    # ------------------------------------------------------------ 2. Thanh vien
    s = content(T("Nhóm thực hiện", "Our team"), T("Giới thiệu", "Introduction"))
    members = [
        ("huy", T("Nhóm trưởng · Backend", "Team lead · Backend"),
         [T("Kiến trúc phân lớp, Ports & Adapters", "Layered architecture, Ports & Adapters"),
          T("REST API Spring Boot, tầng lưu trữ S3", "Spring Boot REST API, S3 storage layer"),
          T("JWT, BCrypt, CSP; CSDL + Flyway", "JWT, BCrypt, CSP; database + Flyway")],
         T("Phần 1 · 2 · 5", "Parts 1 · 2 · 5")),
        ("hung", T("Giao diện · Kiểm thử", "Frontend · Testing"),
         [T("Giao diện web: quản lý file, xem trước, chia sẻ", "Web UI: file manager, preview, sharing"),
          T("Kiểm thử JUnit, MockMvc, Testcontainers", "Tests with JUnit, MockMvc, Testcontainers"),
          T("Rà soát bảo mật, soạn slide và báo cáo", "Security review, slides and report")],
         T("Phần 3", "Part 3")),
        ("khanh", T("Hạ tầng · DevOps", "Infrastructure · DevOps"),
         [T("Docker nhiều giai đoạn, Docker Compose", "Multi-stage Docker, Docker Compose"),
          T("Pipeline GitHub Actions, quét Trivy", "GitHub Actions pipeline, Trivy scan"),
          T("Terraform, AWS, Prometheus + Grafana", "Terraform, AWS, Prometheus + Grafana")],
         T("Phần 4", "Part 4")),
    ]
    for i, (k, role, duties, part) in enumerate(members):
        name, mssv, ini, col = TEAM[k]
        x = 0.6 + i * 4.13
        box(s, x, 1.65, 3.9, 4.25, WHITE)
        circle(s, x + 0.3, 1.95, 1.0, col, ini, 22, font=HEAD)
        text(s, x + 1.5, 2.0, 2.3, 0.45, name, 18, NAVY, True, font=HEAD)
        text(s, x + 1.5, 2.48, 2.3, 0.35, f"MSSV  {mssv}" if LANG == "vi" else f"Student ID  {mssv}", 13, MUTED)
        chip(s, x + 0.3, 3.2, 3.3, role, TINT, BLUE, 13)
        bullets(s, x + 0.3, 3.75, 3.35, 1.6, duties, 14, INK, gap=6)
        icon(s, "person", x + 0.3, 5.3, 0.38, None, ORANGE, ratio=0.9)
        text(s, x + 0.75, 5.3, 2.9, 0.38, T("Trình bày: ", "Presents: ") + f"**{part}**", 13.5, MUTED, anchor=MSO_ANCHOR.MIDDLE, hl=NAVY)
    callout(s, 0.6, 6.1, 12.13, 0.68, T("Giảng viên hướng dẫn: **TS. Hoàng Hữu Đức**  ·  Cả nhóm cùng thống nhất kiến trúc, review chéo mã nguồn và kiểm thử",
                                        "Supervisor: **Dr. Hoàng Hữu Đức**  ·  The whole team agreed on the architecture, cross-reviewed code and tested together"),
            "people", TINT, BLUE, 14.5)
    notes(s, "Nhóm em gồm ba thành viên. Huy là nhóm trưởng, phụ trách kiến trúc và backend, sẽ trình bày phần tổng quan, kiến trúc và kết luận. "
             "Hùng phụ trách giao diện và kiểm thử, trình bày phần sản phẩm, bảo mật và kiểm thử. Khánh phụ trách hạ tầng và DevOps, trình bày phần container, CI/CD và AWS.",
          "Our team has three members. Huy leads the team and owns the architecture and backend; he presents the overview, design and conclusion. "
          "Hung built the UI and tests and presents the product, security and testing part. Khanh owns infrastructure and DevOps and presents containers, CI/CD and AWS.")

    # ------------------------------------------------------------ 3. Muc luc
    s = content(T("Nội dung trình bày", "Agenda"), T("Giới thiệu", "Introduction"))
    parts = [("target", T("Tổng quan đề tài", "Project overview"), T("Bối cảnh, bài toán và bốn mục tiêu", "Context, problem and four goals"), "huy"),
             ("network", T("Kiến trúc & thiết kế", "Architecture & design"), T("Thành phần, Ports & Adapters, CSDL, luồng upload", "Components, Ports & Adapters, database, upload flow"), "huy"),
             ("shield", T("Sản phẩm, bảo mật & kiểm thử", "Product, security & testing"), T("Demo giao diện, JWT, chống XSS, 22 ca test", "UI demo, JWT, XSS defense, 22 tests"), "hung"),
             ("box", T("Container, CI/CD & AWS", "Containers, CI/CD & AWS"), T("Docker, GitHub Actions, Terraform, sự cố thật", "Docker, GitHub Actions, Terraform, real incidents"), "khanh"),
             ("check", T("Kết luận", "Conclusion"), T("Bài học và hướng phát triển", "Lessons and future work"), "huy")]
    for i, (ic, t, d, who) in enumerate(parts):
        x = 0.6 + i * 2.47
        box(s, x, 1.7, 2.27, 3.95, WHITE)
        text(s, x + 0.25, 1.95, 1.2, 0.6, f"{i + 1:02d}", 30, ORANGE_T, True, font=HEAD)
        icon(s, ic, x + 1.47, 2.0, 0.56, BLUE if i % 2 == 0 else NAVY)
        text(s, x + 0.25, 2.85, 1.85, 0.9, t, 17, NAVY, True)
        text(s, x + 0.25, 3.75, 1.85, 1.0, d, 13.5, MUTED)
        name, _, ini, col = TEAM[who]
        circle(s, x + 0.25, 4.95, 0.42, col, ini, 10)
        text(s, x + 0.77, 4.88, 1.45, 0.56, name, 12, INK, anchor=MSO_ANCHOR.MIDDLE)
    callout(s, 0.6, 5.95, 12.13, 0.8, T("Mỗi phần do **thành viên trực tiếp thực hiện** trình bày  ·  Cuối buổi: **demo trực tiếp** và hỏi đáp",
                                        "Each part is presented by **the member who built it**  ·  At the end: **live demo** and Q&A"), "people", TINT, BLUE)
    notes(s, "Bài trình bày gồm năm phần, mỗi phần do thành viên trực tiếp thực hiện trình bày.",
          "The talk has five parts; each part is presented by the member who built it.")

    # ============================================================ PHAN 1
    section(1, T("Tổng quan đề tài", "Project overview"),
            [T("Bối cảnh và mục tiêu", "Context and goals"), T("Khảo sát các giải pháp hiện có", "Survey of existing solutions"),
             T("Kiến thức nền Amazon S3", "Amazon S3 fundamentals"), T("Tác nhân và chức năng", "Actors and use cases")], "huy")

    s = content(T("Bài toán: lưu trữ linh hoạt, an toàn, tự động", "Problem: flexible, secure, automated storage"))
    box(s, 0.6, 1.7, 5.3, 5.05, WHITE)
    text(s, 0.95, 1.95, 4.7, 0.4, T("Thực trạng", "Context"), 19, NAVY, True, font=HEAD)
    issues = [("upload", T("Nhu cầu lưu trữ và chia sẻ file trực tuyến tăng mạnh", "Demand for online file storage and sharing keeps growing")),
              ("db", T("Object storage chuẩn **S3** là nền của mọi cloud drive", "S3-style **object storage** underpins every cloud drive")),
              ("warn", T("Triển khai thủ công dễ lỗi, khó tái tạo môi trường", "Manual deployment is error-prone and hard to reproduce")),
              ("link", T("Phụ thuộc một nhà cung cấp gây rủi ro (vendor lock-in)", "Depending on one provider is risky (vendor lock-in)"))]
    for i, (ic, t) in enumerate(issues):
        y = 2.6 + i * 1.02
        icon(s, ic, 0.95, y, 0.5, TINT, BLUE)
        text(s, 1.65, y - 0.04, 4.0, 0.9, t, 15, INK, hl=NAVY)
    text(s, 6.3, 1.75, 6.4, 0.4, T("Bốn mục tiêu của đề tài", "Four project goals"), 19, NAVY, True, font=HEAD)
    goals = [(T("Ứng dụng web hoàn chỉnh", "A complete web app"), T("Tài khoản, upload, thư mục, xem trước, chia sẻ, quota", "Accounts, upload, folders, preview, sharing, quota")),
             (T("Kiến trúc tương thích S3", "S3-compatible architecture"), T("Chạy trên AWS S3 hoặc S3 tự host, không sửa mã", "Runs on AWS S3 or self-hosted S3 with no code change")),
             (T("Container hóa + hạ tầng dưới dạng mã", "Containers + infrastructure as code"), T("Docker Compose cho máy cá nhân, Terraform cho AWS", "Docker Compose locally, Terraform on AWS")),
             (T("CI/CD tự động", "Automated CI/CD"), T("Test → build image → quét lỗ hổng → deploy → smoke test", "Test → build image → scan → deploy → smoke test"))]
    for i, (t, d) in enumerate(goals):
        y = 2.35 + i * 1.1
        box(s, 6.3, y, 6.43, 0.95, WHITE)
        tile(s, 6.48, y + 0.17, 0.6, [BLUE, ORANGE, NAVY, SKY][i], str(i + 1), 18)
        text(s, 7.3, y + 0.1, 5.3, 0.38, t, 16.5, NAVY, True)
        text(s, 7.3, y + 0.5, 5.3, 0.4, d, 13.5, MUTED)
    notes(s, "Nhu cầu lưu trữ trực tuyến tăng, object storage chuẩn S3 là nền tảng chung, nhưng triển khai thủ công dễ lỗi và phụ thuộc một nhà cung cấp là rủi ro. "
             "Từ đó nhóm đặt bốn mục tiêu: ứng dụng hoàn chỉnh, kiến trúc tương thích S3, container hóa cùng hạ tầng dưới dạng mã, và CI/CD tự động.",
          "Online storage demand grows and S3-style object storage is the common foundation, but manual deployment is fragile and single-vendor dependence is risky. "
          "So we set four goals: a complete app, an S3-compatible architecture, containers plus infrastructure as code, and fully automated CI/CD.")

    # ============================================================ PHAN 2
    section(2, T("Kiến trúc & thiết kế", "Architecture & design"),
            [T("Kiến trúc tổng thể, Ports & Adapters", "Overall architecture, Ports & Adapters"), T("Cơ sở dữ liệu và biểu đồ lớp", "Database and class diagram"),
             T("Luồng upload, chia sẻ, presigned URL", "Upload, sharing and presigned URL flows"), T("Mã nguồn và công nghệ", "Source code and tech stack")], "huy")

    s = content(T("Kiến trúc: tách metadata khỏi nội dung file", "Architecture: metadata apart from file content"))
    figure(s, os.path.join(FIG, "architecture.png"), 0.6, 1.7, 8.3, 5.05)
    icon_rows(s, [("db", "PostgreSQL", T("Người dùng, thư mục ảo, metadata, link chia sẻ", "Users, virtual folders, metadata, share links")),
                  ("archive", "Object storage", T("Nội dung file, key phẳng owner/uuid", "File bytes under flat owner/uuid keys")),
                  ("key", "Presigned URL", T("Trình duyệt tải thẳng từ S3, giảm tải server", "Browser downloads from S3, offloading the app")),
                  ("pulse", "Prometheus", T("Thu thập metrics, Caddy lo HTTPS", "Collects metrics; Caddy handles HTTPS"))],
              9.2, 1.85, 3.55, 1.25, colors=[BLUE, ORANGE, NAVY, SKY])
    notes(s, "Mấu chốt là tách metadata và nội dung. Metadata nằm ở PostgreSQL để truy vấn và phân quyền; nội dung nằm ở object storage. "
             "Thư mục là thư mục ảo nên đổi tên hay di chuyển không phải copy dữ liệu trên S3. Caddy lo HTTPS, Prometheus thu thập metrics.",
          "The key idea is separating metadata from content: metadata lives in PostgreSQL for queries and authorization, bytes live in object storage. "
          "Folders are virtual, so renaming or moving never copies S3 data. Caddy terminates HTTPS and Prometheus scrapes metrics.")

    s = content(T("Ports & Adapters: một mã nguồn, nhiều nhà cung cấp S3", "Ports & Adapters: one codebase, many S3 providers"))
    figure(s, os.path.join(FIG, "layers.png"), 0.6, 1.7, 7.4, 5.05)
    bullets(s, 8.35, 1.85, 4.4, 2.9, [
        T("Interface **ObjectStorage**: put · get · delete · presign", "**ObjectStorage** interface: put · get · delete · presign"),
        T("**S3ObjectStorage** (AWS SDK v2) chạy với AWS S3, SeaweedFS, Ceph, MinIO", "**S3ObjectStorage** (AWS SDK v2) works with AWS S3, SeaweedFS, Ceph, MinIO"),
        T("**LocalObjectStorage** cho dev/test", "**LocalObjectStorage** for dev and tests"),
        T("Đổi backend chỉ bằng biến môi trường", "Switch backends with environment variables only")], 15, hl=NAVY)
    box(s, 8.35, 4.95, 4.38, 1.8, PEACH, radius=0.1, shade=False)
    icon(s, "bolt", 8.6, 5.15, 0.46, ORANGE)
    text(s, 9.2, 5.15, 3.4, 0.46, T("Minh chứng thực tế", "Real-world proof"), 15.5, ORANGE_T, True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 8.6, 5.72, 3.95, 1.0, T("MinIO community ngừng phát hành (410 Gone) → chuyển SeaweedFS, không sửa dòng nghiệp vụ nào",
                                    "MinIO community builds stopped (410 Gone) → moved to SeaweedFS without touching business code"), 14, INK)
    notes(s, "Tầng lưu trữ được trừu tượng hóa bằng interface ObjectStorage. Khi MinIO bản cộng đồng ngừng phát hành, nhóm chuyển sang SeaweedFS chỉ bằng cấu hình – minh chứng rõ nhất cho kiến trúc tương thích S3.",
          "Storage sits behind the ObjectStorage interface. When MinIO community builds stopped, we switched to SeaweedFS by configuration only – the clearest proof of the S3-compatible design.")

    s = content(T("Cơ sở dữ liệu: 4 bảng, quản lý bằng Flyway", "Database: 4 tables managed by Flyway"))
    figure(s, os.path.join(FIG, "erd.png"), 0.6, 1.7, 8.2, 5.05)
    bullets(s, 9.15, 1.9, 3.6, 4.8, [
        T("Thư mục dạng cây, parent_id **ON DELETE CASCADE**", "Folder tree, parent_id **ON DELETE CASCADE**"),
        T("**object_key** duy nhất ánh xạ tới S3", "Unique **object_key** maps to S3"),
        T("Token chia sẻ **192 bit**, có hạn dùng", "**192-bit** share tokens with expiry"),
        T("Migration có phiên bản, chạy trên PostgreSQL và H2", "Versioned migrations on PostgreSQL and H2"),
        T("Index (owner, folder) cho truy vấn nhanh", "(owner, folder) index for fast listing")], 15, hl=NAVY)
    notes(s, "Bốn bảng users, folders, files và share_links. Schema quản lý bằng Flyway thay vì để Hibernate tự sinh.",
          "Four tables: users, folders, files and share_links. The schema is versioned with Flyway instead of Hibernate auto-DDL.")

    s = content(T("Luồng upload: S3 trước, metadata sau", "Upload flow: S3 first, metadata second"))
    figure(s, os.path.join(FIG, "sequence.png"), 0.6, 1.7, 8.1, 5.05)
    steps = [T("Xác thực JWT, kiểm tra quota", "Verify JWT, check quota"), T("PutObject lên S3 trước", "PutObject to S3 first"),
             T("Ghi metadata; lỗi → xóa object", "Save metadata; on error delete object"), T("Xóa: commit DB rồi mới xóa object", "Delete: commit DB, then remove object")]
    for i, t in enumerate(steps):
        y = 1.85 + i * 1.0
        tile(s, 9.05, y, 0.6, [BLUE, ORANGE, NAVY, SKY][i], str(i + 1), 17)
        text(s, 9.85, y, 2.9, 0.6, t, 15, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    callout(s, 9.05, 5.95, 3.68, 0.8, T("Không bao giờ có metadata trỏ tới object không tồn tại", "Metadata never points to a missing object"), "check", TINT, BLUE, 13.5)
    notes(s, "Thứ tự ghi được thiết kế để không mất dữ liệu: upload thì ghi S3 trước rồi mới ghi DB, DB lỗi thì xóa object; xóa thì commit DB xong mới xóa object.",
          "Write order prevents data loss: on upload we write S3 first then the database, deleting the object if the database fails; on delete we commit the database first.")

    # ============================================================ PHAN 3
    section(3, T("Sản phẩm, bảo mật & kiểm thử", "Product, security & testing"),
            [T("Tính năng và demo giao diện", "Features and UI walkthrough"), T("Xác thực JWT, link chia sẻ", "JWT authentication, share links"),
             T("Phòng thủ nhiều lớp, chống XSS", "Defense in depth, XSS protection"), T("Kết quả 22 ca kiểm thử", "Results of 22 tests")], "hung")

    s = content(T("Tám nhóm tính năng chính", "Eight core feature groups"))
    cards(s, [("person", T("Tài khoản JWT", "JWT accounts"), T("BCrypt, khóa tạm sau 5 lần sai", "BCrypt, lockout after 5 failures")),
              ("upload", T("Upload kéo-thả", "Drag-and-drop upload"), T("Nhiều file, thanh tiến độ, 100 MB/file", "Multiple files, progress, 100 MB each")),
              ("folder", T("Thư mục lồng nhau", "Nested folders"), T("Breadcrumb, kéo file vào thư mục", "Breadcrumbs, drag files into folders")),
              ("eye", T("Xem trước", "Preview"), T("Ảnh, PDF, video, audio, mã nguồn", "Images, PDF, video, audio, code")),
              ("share", T("Chia sẻ link", "Share links"), T("Hạn 1 giờ – 30 ngày, đếm lượt, thu hồi", "1 hour – 30 days, counted, revocable")),
              ("key", "Presigned URL", T("Tải trực tiếp từ S3 trong 15 phút", "Direct S3 download for 15 minutes")),
              ("chart", T("Quota & thống kê", "Quota & stats"), T("1 GB/người, phân bố theo loại file", "1 GB per user, usage by file type")),
              ("star", T("Trải nghiệm", "Experience"), T("Tìm kiếm, gắn sao, sáng/tối, mobile", "Search, stars, light/dark, mobile"))],
          4, ch=2.25, gy=0.3, dsize=14)
    notes(s, "Tám nhóm tính năng chính, tất cả đều được kiểm thử tự động qua API.", "Eight feature groups, all covered by automated API tests.")

    s = content(T("Đăng nhập và trang quản lý file", "Sign-in and file manager"))
    x, y, w, h = shot(s, os.path.join(SHOT, "01-login.png"), 0.6, 1.75, w=5.9)
    text(s, 0.6, y + h + 0.15, 5.9, 0.35, T("Đăng nhập / đăng ký – báo lỗi rõ ràng, khóa sau 5 lần sai", "Sign in / sign up – clear errors, lockout after 5 failures"), 13.5, MUTED)
    x, y, w, h = shot(s, os.path.join(SHOT, "02-dashboard-grid.png"), 6.83, 1.75, w=5.9)
    text(s, 6.83, y + h + 0.15, 5.9, 0.35, T("Trang chính: thư mục, file, thanh dung lượng theo loại", "Home: folders, files, storage bar by type"), 13.5, MUTED)
    callout(s, 0.6, 6.0, 12.13, 0.75, T("Giao diện viết bằng **JavaScript thuần**, không framework, không bước build – tuân thủ CSP script-src 'self'",
                                        "UI written in **plain JavaScript** – no framework, no build step – compliant with CSP script-src 'self'"), "code", TINT, BLUE)
    notes(s, "Màn hình đăng nhập và trang chính. Trang chính có thư mục, file dạng lưới có ảnh thu nhỏ và thanh dung lượng theo loại file.",
          "The sign-in screen and home page, with folders, a thumbnail grid and a storage bar split by file type.")

    s = content(T("Xem trước và chia sẻ file", "Preview and sharing"))
    _, y, _, h = shot(s, os.path.join(SHOT, "04-preview.png"), 0.6, 1.7, w=6.2)
    text(s, 0.6, y + h + 0.12, 6.4, 0.35, T("Xem trước ảnh, PDF, video, mã nguồn ngay trong trình duyệt", "Preview images, PDF, video and code in the browser"), 13.5, MUTED)
    for i, (f, t, cap) in enumerate([("07-share-dialog.png", T("Tạo link chia sẻ", "Create a share link"), T("Chọn hạn dùng, sao chép, thu hồi", "Pick expiry, copy, revoke")),
                                     ("10-public-share.png", T("Trang công khai", "Public page"), T("Khách tải file không cần đăng nhập", "Guests download without signing in"))]):
        y = 1.7 + i * 2.0
        shot(s, os.path.join(SHOT, f), 7.3, y, w=3.0)
        text(s, 10.5, y + 0.2, 2.25, 0.4, t, 16, NAVY, True)
        text(s, 10.5, y + 0.62, 2.25, 1.0, cap, 13.5, MUTED)
    callout(s, 0.6, 6.05, 12.13, 0.7, T("File **HTML/SVG** người dùng tải lên luôn bị ép tải về, không hiển thị inline – chặn XSS lưu trữ",
                                        "User-uploaded **HTML/SVG** files are always forced to download, never rendered inline – blocking stored XSS"), "shield")
    notes(s, "Người dùng xem trước nhiều loại file, tạo link chia sẻ có thời hạn; khách mở link thấy trang tải công khai.",
          "Users preview many file types and create expiring share links; guests see a public download page.")

    s = content(T("Xác thực JWT: stateless, mọi truy vấn lọc theo owner", "JWT auth: stateless, every query filtered by owner"))
    figure(s, os.path.join(FIG, "auth_flow.png"), 0.6, 1.7, 8.3, 3.15)
    figure(s, os.path.join(FIG, "state_login.png"), 0.6, 5.0, 4.0, 1.75, pad=0.08)
    text(s, 4.85, 5.2, 4.05, 1.4, T("Trạng thái đăng nhập: sai **5 lần** → khóa **5 phút** (HTTP 429), tự mở khóa khi hết hạn",
                                    "Login states: **5 failures** → **5-minute** lock (HTTP 429), unlocking automatically"), 14, INK, hl=NAVY)
    bullets(s, 9.25, 1.85, 3.5, 4.9, [
        T("Token **HMAC-SHA**, hạn **24 giờ**, khóa ≥ 32 ký tự", "**HMAC-SHA** token, **24 h** expiry, key ≥ 32 chars"),
        T("Không lưu session → dễ chạy nhiều instance", "No server session → easy to scale out"),
        T("Tài nguyên người khác → **404**, không lộ sự tồn tại", "Other users' resources → **404**, existence hidden"),
        T("BCrypt: có muối, cố ý chậm", "BCrypt: salted and deliberately slow")], 15, hl=NAVY)
    notes(s, "Đăng nhập xong server ký JWT. Filter xác minh chữ ký và hạn, lấy tên người dùng làm owner cho mọi service. Sai năm lần thì khóa năm phút. Nhược điểm của JWT là khó thu hồi trước hạn.",
          "After sign-in the server signs a JWT. A filter verifies signature and expiry and passes the username as owner to every service. Five failures lock the account for five minutes. JWTs are hard to revoke early – a known trade-off.")

    s = content(T("Phòng thủ nhiều lớp: bốn vòng bảo vệ", "Defense in depth: four rings"))
    figure(s, os.path.join(FIG, "defense.png"), 0.6, 1.7, 7.5, 5.05)
    items = [("lock", T("Xác thực & phân quyền", "Auth & authorization"), T("JWT, BCrypt, mọi truy vấn lọc theo owner", "JWT, BCrypt, owner-scoped queries")),
             ("code", T("Chống XSS hai tầng", "Two-layer XSS defense"), T("CSP 'self'; HTML/SVG ép tải, kèm CSP sandbox", "CSP 'self'; HTML/SVG forced download + sandbox")),
             ("doc", T("Kiểm soát đầu vào", "Input control"), T("Làm sạch tên file, chặn path traversal", "Sanitized names, no path traversal")),
             ("cloud", T("Hạ tầng AWS", "AWS infrastructure"), T("IAM tối thiểu, IMDSv2, S3 chặn public, SSE", "Least-privilege IAM, IMDSv2, private S3, SSE"))]
    icon_rows(s, items, 8.45, 1.85, 4.3, 1.22, d=0.56, tsize=16, dsize=13.5, colors=[BLUE, ORANGE, NAVY, SKY])
    notes(s, "Bốn lớp bảo vệ từ ngoài vào trong: hạ tầng AWS, biên Caddy, ứng dụng và dữ liệu. XSS được chặn ở hai tầng: CSP chặt cho giao diện và ép tải về với file HTML, SVG.",
          "Four rings from outside in: AWS, the Caddy edge, the application and the data. XSS is blocked twice: a strict CSP for the UI and forced download for HTML/SVG uploads.")

    s = content(T("Kết quả kiểm thử: 22/22 ca đạt trên CI", "Test results: 22/22 passing in CI"))
    for i, (n, d, c) in enumerate([("22/22", T("ca test đạt", "tests passing"), BLUE), ("~80%", T("độ phủ dòng (JaCoCo)", "line coverage (JaCoCo)"), ORANGE_T),
                                   ("4", T("ca integration thật", "real integration tests"), NAVY), ("0", T("ca bị bỏ qua", "skipped tests"), SKY)]):
        stat(s, 0.6 + i * 3.08, 1.7, 2.86, 1.6, n, d, c, 38)
    grid(s, 0.6, 3.55, [3.6, 0.9, 7.63], [T("Lớp test", "Test class"), T("Ca", "#"), T("Điều được kiểm chứng", "What it verifies")],
         [["JwtServiceTest", "3", T("Token đúng / sai khóa / hết hạn", "Valid / wrong key / expired token")],
          ["UnitTests", "4", T("Tên file, phân loại, token chia sẻ, khóa đăng nhập", "File names, types, share tokens, login lockout")],
          [T("ApiFlowTest (MockMvc)", "ApiFlowTest (MockMvc)"), "11", T("401, 409, 429, cô lập user, quota 413, chia sẻ, chống XSS", "401, 409, 429, user isolation, 413 quota, sharing, XSS")],
          ["PostgresMigrationIT", "1", T("Flyway + Hibernate trên PostgreSQL 16 thật", "Flyway + Hibernate on real PostgreSQL 16")],
          ["S3ObjectStorageIT", "3", T("Put/Get/Delete, presigned URL trên SeaweedFS thật", "Put/Get/Delete, presigned URL on real SeaweedFS")]],
         size=13.5, row_h=0.5, head_h=0.45)
    notes(s, "Hai mươi hai ca đều đạt trên GitHub Actions: ba ca JWT, bốn ca unit, mười một ca API, một ca migration trên PostgreSQL thật và ba ca S3 trên SeaweedFS thật. Độ phủ khoảng 80%.",
          "All 22 tests pass on GitHub Actions: 3 JWT, 4 unit, 11 API, 1 migration on real PostgreSQL and 3 S3 tests on real SeaweedFS, with about 80% line coverage.")

    # ============================================================ PHAN 4
    section(4, T("Container, CI/CD & AWS", "Containers, CI/CD & AWS"),
            [T("Docker nhiều giai đoạn, Docker Compose", "Multi-stage Docker, Docker Compose"), T("Pipeline GitHub Actions", "GitHub Actions pipeline"),
             T("Hạ tầng AWS bằng Terraform", "AWS infrastructure with Terraform"), T("Giám sát, sự cố thật, chi phí", "Monitoring, real incidents, cost")], "khanh")

    s = content(T("Container hóa với Docker và Docker Compose", "Containerization with Docker and Compose"))
    code_panel(s, 0.6, 1.7, 5.7, 5.05, ["# Stage 1: build (JDK + Maven)", "FROM maven:3.9-eclipse-temurin-21 AS build", "RUN mvn package && java -Djarmode=tools \\",
                                         "    -jar app.jar extract --layers", "", "# Stage 2: runtime (JRE only)", "FROM eclipse-temurin:21-jre",
                                         "COPY dependencies/ application/ ./", "USER appuser", "HEALTHCHECK curl /actuator/health", "",
                                         "# Chạy cả hệ thống" if LANG == "vi" else "# Run the whole stack", "docker compose up -d --build",
                                         "docker compose --profile proxy \\", "    --profile monitoring up -d"], 13)
    svc = [("server", "app", T("Spring Boot, chờ DB & S3 healthy", "Spring Boot, waits for DB & S3"), BLUE),
           ("db", "postgres", T("PostgreSQL 16, volume bền vững", "PostgreSQL 16, persistent volume"), NAVY),
           ("archive", "seaweedfs", T("S3 API :8333 tự host", "Self-hosted S3 API :8333"), ORANGE),
           ("lock", "caddy", T("HTTPS tự động (profile proxy)", "Automatic HTTPS (proxy profile)"), SKY),
           ("pulse", "prometheus + grafana", T("Giám sát (profile monitoring)", "Monitoring (monitoring profile)"), BLUE)]
    for i, (ic, t, d, c) in enumerate(svc):
        y = 1.7 + i * 1.03
        box(s, 6.65, y, 6.08, 0.88, WHITE)
        icon(s, ic, 6.85, y + 0.17, 0.54, c)
        text(s, 7.6, y + 0.1, 5.0, 0.36, t, 16, NAVY, True, font="Consolas")
        text(s, 7.6, y + 0.47, 5.0, 0.36, d, 13.5, MUTED)
    notes(s, "Dockerfile nhiều giai đoạn, tách layer để build nhanh, chạy bằng user thường và có healthcheck. Docker Compose dựng cả hệ thống bằng một lệnh.",
          "A multi-stage Dockerfile with layered jars for fast builds, a non-root user and a healthcheck. Compose starts the whole system with one command.")

    s = content(T("Pipeline CI/CD tự động với GitHub Actions", "Automated CI/CD with GitHub Actions"))
    figure(s, os.path.join(FIG, "cicd.png"), 0.6, 1.7, 12.13, 3.55, pad=0.15)
    for i, (n, d, c) in enumerate([("3", T("job: test → image → deploy", "jobs: test → image → deploy"), BLUE),
                                   ("2", T("tag: latest + sha-<commit>", "tags: latest + sha-<commit>"), ORANGE_T),
                                   ("90s", T("smoke test sau deploy", "post-deploy smoke test"), NAVY)]):
        x = 0.6 + i * 4.1
        box(s, x, 5.5, 3.93, 1.25, WHITE)
        text(s, x + 0.25, 5.5, 1.15, 1.25, n, 32, c, True, anchor=MSO_ANCHOR.MIDDLE, font=HEAD)
        text(s, x + 1.4, 5.5, 2.4, 1.25, d, 14.5, INK, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "Mỗi lần push, pipeline chạy test kể cả integration test, build image, quét lỗ hổng bằng Trivy, đẩy lên GHCR và tự deploy, sau đó smoke test. Image gắn tag theo commit nên rollback dễ.",
          "On every push the pipeline runs tests including integration tests, builds the image, scans it with Trivy, pushes to GHCR, deploys and smoke-tests. Commit-tagged images make rollback easy.")

    s = content(T("Triển khai trên AWS bằng Terraform", "Deploying to AWS with Terraform"))
    figure(s, os.path.join(FIG, "aws.png"), 0.6, 1.7, 8.0, 5.05)
    icon_rows(s, [("archive", "Amazon S3", T("Chặn public, SSE-AES256, versioning, lifecycle, CORS", "Private, SSE-AES256, versioning, lifecycle, CORS")),
                  ("key", "IAM role", T("Chỉ Get/Put/Delete trên đúng 1 bucket", "Only Get/Put/Delete on one bucket")),
                  ("server", "EC2", T("Ubuntu 24.04, IMDSv2, EBS mã hóa, Elastic IP", "Ubuntu 24.04, IMDSv2, encrypted EBS, Elastic IP")),
                  ("globe", T("Chạy thật ở Sydney", "Live in Sydney"), T("Upload, presigned URL, chia sẻ đều đạt", "Upload, presigned URLs, sharing all passed"))],
              8.9, 1.85, 3.85, 1.25, d=0.56, tsize=16, dsize=13.5, colors=[ORANGE, BLUE, NAVY, SKY])
    notes(s, "Hạ tầng AWS mô tả bằng Terraform. Ứng dụng dùng Amazon S3 thật, lấy credential tạm từ IAM role nên không cần lưu access key. Hệ thống đã chạy thật ở Sydney và kiểm thử đầu cuối qua Internet.",
          "The AWS stack is defined in Terraform. The app uses real Amazon S3 with temporary credentials from the IAM role, so no access keys are stored. It ran live in Sydney and passed end-to-end checks.")

    s = content(T("Sự cố thật và bài học rút ra", "Real incidents and lessons learned"))
    grid(s, 0.6, 1.7, [3.0, 4.3, 4.83], [T("Sự cố", "Incident"), T("Nguyên nhân gốc", "Root cause"), T("Khắc phục", "Fix")],
         [[T("MinIO không tải được", "MinIO unavailable"), T("Bản community ngừng phát hành (410)", "Community builds discontinued (410)"), T("Chuyển SeaweedFS chỉ bằng cấu hình", "Switched to SeaweedFS by config")],
          [T("CI xanh giả", "False green CI"), T("Testcontainers 1.19 bỏ qua 4 ca", "Testcontainers 1.19 skipped 4 tests"), T("Nâng 1.21.4 + kiểm tra skipped = 0", "Upgrade to 1.21.4 + skipped = 0 check")],
          [T("Không lấy được credential IAM", "No IAM credentials"), T("IMDSv2 hop limit = 1, container cần 2", "IMDSv2 hop limit 1, container needs 2"), "http_put_response_hop_limit = 2"],
          [T("Không pull được image", "Image pull failed"), T("Job deploy thiếu packages: read", "Deploy job lacked packages: read"), T("Thêm quyền + docker login", "Add permission + docker login")],
          [T("Trivy: 65 lỗ hổng", "Trivy: 65 CVEs"), T("Spring Boot 3.3 + thư viện cũ", "Spring Boot 3.3 + old libraries"), T("Lên Boot 3.5.16, override, apt upgrade → còn 2", "Boot 3.5.16, overrides, apt upgrade → 2 left")],
          [T("Giao diện thiếu nhất quán", "Inconsistent UI"), T("Bảng màu rời rạc, thiếu phân cấp", "Scattered palette, weak hierarchy"), T("Design token, serif, sáng/tối", "Design tokens, serif, light/dark")]],
         size=13.5, row_h=0.72)
    notes(s, "Sáu sự cố thật. MinIO ngừng phát hành nên chuyển SeaweedFS. CI báo xanh giả vì test bị bỏ qua. IMDSv2 hop limit làm container không lấy được credential. Thiếu quyền đọc package. "
             "Trivy ban đầu báo 65 lỗ hổng, sau nâng cấp còn 2 lỗi chỉ vá ở Spring 7. Cuối cùng là thiết kế lại giao diện.",
          "Six real incidents: MinIO discontinued, a false green CI, the IMDSv2 hop limit, a missing package permission, 65 CVEs reduced to 2 that only Spring 7 fixes, and a UI redesign.")

    # ============================================================ PHAN 5
    section(5, T("Kết luận", "Conclusion"),
            [T("Quyết định thiết kế và đánh đổi", "Design decisions and trade-offs"), T("Hạn chế và hướng phát triển", "Limitations and future work"),
             T("Bài học kinh nghiệm", "Lessons learned")], "huy")

    s = content(T("Kết luận và hướng phát triển", "Conclusion and future work"))
    box(s, 0.6, 1.7, 6.05, 5.05, WHITE)
    text(s, 0.9, 1.9, 5.5, 0.45, T("Kết quả & bài học", "Results & lessons"), 19, NAVY, True, font=HEAD)
    lessons = [T("Chuẩn **S3** + Ports & Adapters: đổi MinIO → SeaweedFS → Amazon S3 không sửa nghiệp vụ", "**S3** standard + Ports & Adapters: MinIO → SeaweedFS → Amazon S3 with no business-code change"),
               T("Thứ tự ghi S3/DB hợp lý thay cho giao dịch phân tán", "A careful S3/DB write order instead of distributed transactions"),
               T("Kiểm thử trên môi trường thật: **22/22** ca đạt, lộ lỗi hop limit và CI xanh giả", "Testing on real systems: **22/22** passing, exposing hop-limit and false-green bugs"),
               T("IaC + CI/CD: dựng, deploy, hủy AWS bằng một lệnh; Trivy **65 → 2** lỗ hổng", "IaC + CI/CD: create, deploy, destroy AWS in one command; Trivy **65 → 2** CVEs")]
    for i, t in enumerate(lessons):
        y = 2.55 + i * 1.03
        tile(s, 0.9, y + 0.19, 0.52, [BLUE, ORANGE, NAVY, SKY][i], str(i + 1), 15)
        text(s, 1.65, y, 4.8, 0.9, t, 14.5, INK, hl=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 7.0, 1.75, 5.7, 0.45, T("Hướng phát triển", "Future work"), 19, NAVY, True, font=HEAD)
    fut = [("upload", T("Upload trực tiếp lên S3", "Direct-to-S3 upload"), T("Presigned PUT + multipart, vượt giới hạn 100 MB", "Presigned PUT + multipart, beyond the 100 MB limit")),
           ("history", T("Thùng rác và phiên bản", "Trash and versions"), T("Xóa mềm, khôi phục qua S3 versioning", "Soft delete, restore via S3 versioning")),
           ("cloud", T("Dịch vụ managed", "Managed services"), T("RDS Multi-AZ + backup, ECS Fargate, CloudFront", "RDS Multi-AZ + backup, ECS Fargate, CloudFront")),
           ("shield", T("Bảo mật nâng cao", "Stronger security"), T("HTTPS trên AWS, OAuth2, 2FA, Spring Boot 4", "HTTPS on AWS, OAuth2, 2FA, Spring Boot 4"))]
    icon_rows(s, fut, 7.0, 2.4, 5.73, 1.1, d=0.56, tsize=16.5, dsize=14, colors=[BLUE, ORANGE, NAVY, SKY])
    notes(s, "Tổng kết: bám chuẩn S3 giúp đổi nhà cung cấp không sửa nghiệp vụ; thứ tự ghi hợp lý thay cho giao dịch phân tán; kiểm thử trên môi trường thật giúp lộ lỗi sớm; IaC và CI/CD giúp tái tạo môi trường. "
             "Hạn chế hiện tại là upload qua server giới hạn 100 MB, PostgreSQL chung EC2 chưa backup, AWS chưa có HTTPS; đó cũng là các hướng phát triển ưu tiên.",
          "In summary: following the S3 standard let us switch providers without business-code changes; a careful write order replaces distributed transactions; testing on real systems caught bugs early; IaC and CI/CD make environments reproducible. "
          "Current limits – uploads through the server capped at 100 MB, PostgreSQL on the EC2 host without backup, no HTTPS on AWS – are our top future-work items.")
    s = new_slide("end")
    logo(s, x=(W - 0.85 * LOGO_AR) / 2, y=0.7, h=0.85)
    text(s, 0.6, 1.95, 12.13, 1.0, T("Cảm ơn thầy và các bạn đã lắng nghe", "Thank you for listening"), 40, NAVY, True, PP_ALIGN.CENTER, font=HEAD)
    text(s, 0.6, 2.95, 12.13, 0.5, T("Hỏi & đáp  ·  Demo trực tiếp", "Questions & answers  ·  Live demo"), 20, ORANGE_T, align=PP_ALIGN.CENTER)
    demo = [("box", "docker compose up -d --build", T("Chạy toàn bộ hệ thống", "Start the whole system")),
            ("globe", "http://localhost:8080", T("Giao diện web", "Web interface")),
            ("doc", "/swagger-ui.html", T("Tài liệu API", "API docs")),
            ("check", "./mvnw verify", T("Chạy kiểm thử", "Run the tests"))]
    for i, (ic, c, d) in enumerate(demo):
        x = 0.85 + i * 2.98
        box(s, x, 3.85, 2.75, 1.75, WHITE)
        icon(s, ic, x + 1.08, 4.03, 0.58, BLUE)
        text(s, x + 0.12, 4.75, 2.51, 0.4, c, 11.5, NAVY, True, PP_ALIGN.CENTER, font="Consolas")
        text(s, x + 0.12, 5.15, 2.51, 0.35, d, 13.5, MUTED, align=PP_ALIGN.CENTER)
    text(s, 0.6, 5.95, 12.13, 0.4, T("Nhóm thực hiện: ", "Team: ") + " · ".join(TEAM[k][0] for k in ("huy", "khanh", "hung"))
         + T("   |   GVHD: TS. Hoàng Hữu Đức", "   |   Supervisor: Dr. Hoàng Hữu Đức"), 14, MUTED, align=PP_ALIGN.CENTER)
    notes(s, "Nhóm em xin cảm ơn thầy và các bạn. Nhóm sẵn sàng demo trực tiếp và trả lời câu hỏi.",
          "Thank you. We are happy to give a live demo and take questions.")
    return prs


if __name__ == "__main__":
    for lang, name in [("vi", "Slide_NimbusDrive_VI.pptx"), ("en", "Slide_NimbusDrive_EN.pptx")]:
        LANG = lang
        prs = build_deck()
        out = os.path.join(HERE, name)
        prs.save(out)
        print("saved", out, len(prs.slides), "slides")

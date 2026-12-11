"""Dung bao cao DO AN CUOI KY (3 chuong) theo form cua file mau (docx) cua truong.

Cach dung:  python build_final_report.py <duong_dan_file_mau.docx> [file_ra.docx]
File mau duoc dung lam goc (giu nguyen bia, trang nhan xet, header/footer, kieu chu);
script thay noi dung bang de tai Nimbus Drive. Sau do mo bang Word, nhan Ctrl+A -> F9 de cap nhat danh muc hinh.
"""
import copy
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FIGDIR = os.path.join(HERE, "figures")
SHOT = os.path.join(ROOT, "docs", "screenshots")
TEMPLATE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TEMPLATE", "")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "BaoCao_DoAn_NimbusDrive.docx")

# ---------------------------------------------------------------- thong tin de tai
TITLE_UP = ("THIẾT KẾ VÀ TRIỂN KHAI NỀN TẢNG LƯU TRỮ FILE ĐÁM MÂY NIMBUS DRIVE "
            "TRÊN KIẾN TRÚC TƯƠNG THÍCH AMAZON S3, TÍCH HỢP CI/CD TỰ ĐỘNG")
TITLE_HEADER = "Thiết kế và triển khai nền tảng lưu trữ file đám mây Nimbus Drive trên kiến trúc tương thích Amazon S3"
ADVISOR = "TS. Hoàng Hữu Đức"
MEMBERS = ["1. Lê Nhật Huy – MSSV 23IT102", "2. Huỳnh Quốc Khánh – MSSV 23IT124", "3. Nguyễn Văn Hùng – MSSV 23IT.B069"]
CLASS = "23SE2"
MONTH_YEAR = "tháng 11 năm 2026"

doc = Document(TEMPLATE)
body = doc.element.body
W_T = qn("w:t")


# ================================================================= tien ich XML
def ptext(el):
    return "".join(t.text or "" for t in el.iter(W_T))


def set_text(p_el, text):
    """Dat noi dung cho 1 w:p: ghi vao w:t dau tien, xoa cac w:t con lai (giu nguyen dinh dang run)."""
    ts = list(p_el.iter(W_T))
    if not ts:
        return
    ts[0].text = text
    ts[0].set(qn("xml:space"), "preserve")
    for t in ts[1:]:
        t.text = ""


def set_run_size(p_el, half_points, bold=None):
    for r in p_el.iter(qn("w:r")):
        rPr = r.find(qn("w:rPr"))
        if rPr is None:
            rPr = OxmlElement("w:rPr")
            r.insert(0, rPr)
        for tag in ("w:sz", "w:szCs"):
            e = rPr.find(qn(tag))
            if e is None:
                e = OxmlElement(tag)
                rPr.append(e)
            e.set(qn("w:val"), str(half_points))
        if bold:
            if rPr.find(qn("w:b")) is None:
                rPr.insert(0, OxmlElement("w:b"))


def remove(el):
    el.getparent().remove(el)


children = list(body)
idx = {}
for i, el in enumerate(children):
    t = ptext(el).strip()
    if el.tag == qn("w:p"):
        if t.startswith("NHẬN XÉT CỦA GIẢNG VIÊN") and "nhanxet" not in idx:
            idx["nhanxet"] = i
        elif t == "LỜI CẢM ƠN":
            idx["thanks"] = i
        elif t.startswith("DANH MỤC HÌNH"):
            idx["figs"] = i
        elif t == "DANH MỤC VIẾT TẮT":
            idx["abbr"] = i
        elif t == "MỞ ĐẦU" and "intro" not in idx:
            idx["intro"] = i
    elif el.tag == qn("w:tbl") and "abbr" in idx and "abbr_tbl" not in idx:
        idx["abbr_tbl"] = i
sect_idx = next(i for i in range(idx["abbr"], idx["intro"]) if children[i].find(".//" + qn("w:sectPr")) is not None)

# ================================================================= 1. BIA (2 bia giong nhau)
covers = children[: idx["nhanxet"]]
for el in covers:
    if el.tag != qn("w:p"):
        continue
    t = ptext(el).strip()
    if t == "THỰC TẬP THỰC TẾ":
        set_text(el, "ĐỒ ÁN CUỐI KỲ")
        nxt = el.getnext()
        if nxt is not None and not ptext(nxt).strip():          # dong trong ngay sau -> dong ten mon hoc
            sub = copy.deepcopy(el)
            set_text(sub, "MÔN HỌC: ĐIỆN TOÁN ĐÁM MÂY")
            set_run_size(sub, 30, bold=True)
            nxt.addprevious(sub)
            remove(nxt)
    elif t.startswith("XÂY DỰNG HỆ THỐNG CRM"):
        set_text(el, TITLE_UP)
    elif t.startswith("Đà Nẵng, tháng"):
        set_text(el, f"Đà Nẵng, {MONTH_YEAR}")

rows_spec = [("Nhóm thực hiện", ":", MEMBERS[0]), ("", "", MEMBERS[1]), ("", "", MEMBERS[2]),
             ("Lớp", ":", CLASS), ("Môn học", ":", "Điện toán đám mây"),
             ("Giảng viên hướng dẫn", ":", ADVISOR), ("Người hướng dẫn", ":", ADVISOR)]
for tbl_el in [e for e in covers if e.tag == qn("w:tbl")]:
    trs = tbl_el.findall(qn("w:tr"))
    proto = copy.deepcopy(trs[0])
    for tr in trs:
        tbl_el.remove(tr)
    for a, b, c in rows_spec:
        tr = copy.deepcopy(proto)
        for tc, val in zip(tr.findall(qn("w:tc")), (a, b, c)):
            ps = tc.findall(qn("w:p"))
            ts = list(ps[0].iter(W_T))
            if ts:
                ts[0].text = val
                ts[0].set(qn("xml:space"), "preserve")
        tbl_el.append(tr)
    # bot 1 dong trong sau bang de bia khong tran trang (them 2 dong thanh vien)
    nxt = tbl_el.getnext()
    for _ in range(2):
        if nxt is not None and nxt.tag == qn("w:p") and not ptext(nxt).strip() and nxt.find(".//" + qn("w:sectPr")) is None:
            n2 = nxt.getnext()
            remove(nxt)
            nxt = n2

# ================================================================= 2. NHAN XET GVHD
for el in children[idx["nhanxet"]: idx["thanks"]]:
    if el.tag == qn("w:p") and "Đặng Thị Kim Ngân" in ptext(el):
        set_text(el, "  " + ADVISOR)

# ================================================================= 3. LOI CAM ON
thanks_paras = []
for el in children[idx["thanks"] + 1: idx["figs"]]:
    if el.tag == qn("w:p") and ptext(el).strip():
        thanks_paras.append(el)
THANKS = [
    "Đồ án cuối kỳ môn Điện toán đám mây là cơ hội để nhóm chúng em vận dụng những kiến thức đã học về lưu trữ đối tượng, "
    "container hóa, hạ tầng dưới dạng mã và tự động hóa triển khai vào một sản phẩm hoàn chỉnh. Trong suốt quá trình thực hiện, "
    "nhóm đã nhận được sự hướng dẫn và giúp đỡ quý báu từ nhiều phía.",
    "Trước hết, nhóm chúng em xin gửi lời cảm ơn chân thành và sâu sắc nhất đến thầy TS. Hoàng Hữu Đức – giảng viên hướng dẫn "
    "đồng thời là người trực tiếp hướng dẫn nhóm. Thầy đã tận tình định hướng đề tài, góp ý về kiến trúc hệ thống, nhắc nhở nhóm "
    "chú trọng kiểm thử và triển khai trên môi trường thật, nhờ đó sản phẩm không chỉ dừng ở bản mô phỏng mà đã chạy được trên AWS.",
    "Nhóm cũng xin cảm ơn quý thầy cô trong Khoa Khoa học máy tính, Trường Đại học Công nghệ Thông tin và Truyền thông Việt - Hàn "
    "đã truyền đạt cho chúng em nền tảng kiến thức vững chắc trong suốt thời gian học tập tại trường, cùng các bạn trong lớp đã "
    "chia sẻ tài liệu, góp ý và thử nghiệm sản phẩm giúp nhóm hoàn thiện hơn.",
    "Do thời gian thực hiện có hạn và kinh nghiệm của các thành viên còn hạn chế, đồ án khó tránh khỏi thiếu sót. Nhóm rất mong "
    "nhận được sự góp ý của thầy và các thầy cô để sản phẩm được hoàn thiện hơn trong tương lai.",
    "Nhóm chúng em xin chân thành cảm ơn!",
]
for el, txt in zip(thanks_paras, THANKS):
    set_text(el, txt)
for el in thanks_paras[len(THANKS):]:
    remove(el)

# ================================================================= 4. DANH MUC HINH ANH (field tu cap nhat)
fig_entries = [e for e in children[idx["figs"] + 1: idx["abbr"]]]
abbr_head = children[idx["abbr"]]
for e in fig_entries:
    remove(e)
# xoa run chua fldChar end bi "dinh" trong tieu de DANH MUC VIET TAT
for r in list(abbr_head.findall(qn("w:r"))):
    if r.find(qn("w:fldChar")) is not None:
        abbr_head.remove(r)


def fld_run(p, kind=None, instr=None, text=None, size=26):
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    for tag in ("w:sz", "w:szCs"):
        e = OxmlElement(tag)
        e.set(qn("w:val"), str(size))
        rPr.append(e)
    r.append(rPr)
    if kind:
        f = OxmlElement("w:fldChar")
        f.set(qn("w:fldCharType"), kind)
        r.append(f)
    if instr:
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = instr
        r.append(it)
    if text is not None:
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = text
        r.append(t)
    p.append(r)


toc_p = OxmlElement("w:p")
pPr = OxmlElement("w:pPr")
ps = OxmlElement("w:pStyle")
ps.set(qn("w:val"), "TableofFigures")
pPr.append(ps)
toc_p.append(pPr)
fld_run(toc_p, "begin")
fld_run(toc_p, instr=' TOC \\h \\z \\c "Hình" ')
fld_run(toc_p, "separate")
fld_run(toc_p, text="Nhấn chuột phải → Update Field (hoặc Ctrl+A rồi F9) để cập nhật danh mục hình ảnh.")
fld_run(toc_p, "end")
abbr_head.addprevious(toc_p)
ppr = abbr_head.find(qn("w:pPr"))
pb = OxmlElement("w:pageBreakBefore")
ppr.append(pb)

# ================================================================= 5. DANH MUC VIET TAT
ABBR = [
    ("Amazon Web Services", "AWS"), ("Application Programming Interface", "API"), ("Content Security Policy", "CSP"),
    ("Continuous Integration / Continuous Delivery", "CI/CD"), ("Cross-Origin Resource Sharing", "CORS"),
    ("Cross-Site Scripting", "XSS"), ("Data Transfer Object", "DTO"), ("Elastic Block Store", "EBS"),
    ("Elastic Compute Cloud", "EC2"), ("GitHub Container Registry", "GHCR"), ("Identity and Access Management", "IAM"),
    ("Infrastructure as Code", "IaC"), ("Insecure Direct Object Reference", "IDOR"),
    ("Instance Metadata Service", "IMDS"), ("Jakarta Persistence API", "JPA"), ("JSON Web Token", "JWT"),
    ("Representational State Transfer", "REST"), ("Server-Side Encryption", "SSE"),
    ("Simple Storage Service", "S3"), ("Software as a Service", "SaaS"), ("Transport Layer Security", "TLS"),
    ("User Interface", "UI"), ("Universally Unique Identifier", "UUID"),
]
abbr_tbl = children[idx["abbr_tbl"]]
trs = abbr_tbl.findall(qn("w:tr"))
head_tr, proto_tr = trs[0], trs[1]
for tr in trs[1:]:
    abbr_tbl.remove(tr)
for n, (a, b) in enumerate(ABBR, 1):
    tr = copy.deepcopy(proto_tr)
    for tc, val in zip(tr.findall(qn("w:tc")), (str(n), a, b)):
        ts = list(tc.iter(W_T))
        if ts:
            ts[0].text = val
            for t in ts[1:]:
                t.text = ""
    abbr_tbl.append(tr)

# ================================================================= 6. HEADER / FOOTER
for sec in doc.sections:
    for _p in sec.header._element.iter(qn("w:p")):
        if ptext(_p).startswith("Xây dựng hệ thống CRM"):
            set_text(_p, TITLE_HEADER)
    for part in (sec.header, sec.footer):
        for t in part._element.iter(W_T):
            s = t.text or ""
            if s.startswith("Xây dựng hệ thống CRM"):
                t.text = TITLE_HEADER
                continue
            s = s.replace("Đặng Thị Kim Ngân", "Hoàng Hữu Đức").replace("ThS.", "TS.")
            if s.strip() == "Th":
                s = s.replace("Th", "T")
            t.text = s

# ================================================================= 7. XOA NOI DUNG CU (MO DAU -> het)
_sp = children[sect_idx]
for _r in list(_sp.findall(qn("w:r"))):
    _sp.remove(_r)
for _e in _sp.findall(qn("w:bookmarkStart")) + _sp.findall(qn("w:bookmarkEnd")):
    _sp.remove(_e)
_ppr = _sp.find(qn("w:pPr"))
if _ppr is not None and _ppr.find(qn("w:pStyle")) is not None:
    _ppr.remove(_ppr.find(qn("w:pStyle")))
_el = children[sect_idx].getnext()
while _el is not None and _el.tag != qn("w:sectPr"):
    _nx = _el.getnext()
    body.remove(_el)
    _el = _nx

# ================================================================= bo dung noi dung moi
FONT_SZ = Pt(13)


def _runs(p, text, bold=False, italic=False, size=FONT_SZ, color=None, font=None):
    parts = text.split("**")
    for k, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(part)
        r.bold = bold or (k % 2 == 1)
        r.italic = italic
        r.font.size = size
        if color:
            r.font.color.rgb = color
        if font:
            r.font.name = font
            r._element.rPr.rFonts.set(qn("w:eastAsia"), font)


def P(text, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, italic=False, after=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Cm(1.25)
    p.alignment = align
    _runs(p, text, bold, italic)
    return p


def BUL(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _runs(p, it)


def H1(text, num=None):
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.page_break_before = True
    p.add_run(f"CHƯƠNG {num}.\t{text}" if num else text)
    return p


def H2(text):
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.add_run(text)
    return p


def H3(text):
    p = doc.add_paragraph(style="Heading 3")
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.add_run(text)
    return p


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def cell_margins(cell, v=70, h=100):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for side, val in (("top", v), ("left", h), ("bottom", v), ("right", h)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(val))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tcPr.append(mar)


def TABLE(header, rows, widths, size=12, center_cols=(), spacer=True):
    """Bang theo form file mau: Table Grid, dong tieu de nen xanh dam chu trang, can giua."""
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        shade(c, "1F4E79")
        cell_margins(c)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            cell_margins(cells[i])
            p = cells[i].paragraphs[0]
            if i in center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _runs(p, v, size=Pt(size))
    for row in t.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
            for p in row.cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.1
                p.paragraph_format.first_line_indent = None
    if spacer:
        _spacer()
    return t


def _spacer():
    sp = doc.add_paragraph()
    pf = sp.paragraph_format
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    pf.line_spacing = Pt(6)
    r = sp.add_run(" ")
    r.font.size = Pt(2)


def CODE(text, size=9.5):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    c.width = Cm(16)
    shade(c, "F2F2F2")
    cell_margins(c, 80, 140)
    c.text = ""
    for k, line in enumerate(text.strip("\n").split("\n")):
        p = c.paragraphs[0] if k == 0 else c.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(size)
    _spacer()


def FIG(path, caption, width=15.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(path, width=Cm(width))
    c = doc.add_paragraph(style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(8)
    cp = c._p

    def run(kind=None, instr=None, text=None):
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        col = OxmlElement("w:color")
        col.set(qn("w:val"), "auto")
        rPr.append(col)
        for tag in ("w:sz", "w:szCs"):
            e = OxmlElement(tag)
            e.set(qn("w:val"), "24")
            rPr.append(e)
        r.append(rPr)
        if kind:
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), kind)
            r.append(f)
        if instr:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = instr
            r.append(it)
        if text is not None:
            t = OxmlElement("w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = text
            r.append(t)
        cp.append(r)

    FIG.n += 1
    run(text="Hình ")
    run("begin")
    run(instr=" SEQ Hình \\* ARABIC ")
    run("separate")
    run(text=str(FIG.n))
    run("end")
    run(text=". " + caption)


FIG.n = 0


# ================================================================= MO DAU
H1("MỞ ĐẦU")
H2("1. Lý do chọn đề tài")
P("Nhu cầu lưu trữ và chia sẻ dữ liệu trực tuyến tăng mạnh cùng với sự phổ biến của làm việc từ xa và học tập trực tuyến. "
  "Các dịch vụ như Google Drive, Dropbox hay OneDrive đều được xây dựng trên nền tảng **lưu trữ đối tượng (object storage)** – loại lưu trữ "
  "có khả năng mở rộng gần như vô hạn, độ bền cao và chi phí thấp. Trong đó, giao thức **Amazon S3** đã trở thành chuẩn de-facto: hầu hết nhà cung cấp "
  "(Google Cloud Storage, Cloudflare R2, DigitalOcean Spaces, Ceph, SeaweedFS, MinIO…) đều cung cấp API tương thích S3.")
P("Bên cạnh đó, phát triển phần mềm hiện đại đòi hỏi ứng dụng được **đóng gói thành container** và **triển khai tự động** qua pipeline CI/CD "
  "để giảm lỗi thủ công và rút ngắn thời gian đưa tính năng tới người dùng. Đề tài kết hợp ba trụ cột của điện toán đám mây: dịch vụ lưu trữ đám mây, "
  "container hóa và tự động hóa vận hành (DevOps), thông qua sản phẩm **Nimbus Drive** – một nền tảng lưu trữ file kiểu Google Drive thu nhỏ.")
H2("2. Mục tiêu của đồ án")
P("Mục tiêu của đề tài là thiết kế, xây dựng và triển khai thực tế một nền tảng lưu trữ file đám mây đáp ứng các yêu cầu sau:")
BUL([
    "Xây dựng ứng dụng web **Nimbus Drive** bằng Spring Boot 3 cho phép đăng ký, tải lên, tổ chức thư mục, xem trước, tìm kiếm và chia sẻ file.",
    "Tách biệt **metadata** (PostgreSQL) và **nội dung file** (object storage); ứng dụng chạy được trên Amazon S3 thật hoặc storage tự host mà không đổi mã nguồn.",
    "Đóng gói bằng **Docker / Docker Compose**; mô tả hạ tầng AWS bằng **Terraform**.",
    "Xây dựng pipeline **GitHub Actions** tự động: build → kiểm thử → build image → quét lỗ hổng → đẩy registry → triển khai → smoke test.",
    "Bảo đảm các yêu cầu phi chức năng: bảo mật, giám sát (observability), dễ mở rộng, dễ di chuyển giữa nhà cung cấp.",
])
H2("3. Đối tượng và phạm vi nghiên cứu")
P("Đối tượng nghiên cứu là kiến trúc lưu trữ đối tượng tương thích S3, mô hình ứng dụng web nhiều lớp bằng Spring Boot, kỹ thuật container hóa, "
  "hạ tầng dưới dạng mã và quy trình CI/CD. Người dùng hướng tới là cá nhân hoặc nhóm nhỏ cần kho lưu trữ riêng (self-hosted) hoặc triển khai trên AWS. "
  "Phạm vi gồm backend REST API, giao diện web, cơ sở dữ liệu, lớp lưu trữ, đóng gói container, hạ tầng AWS và pipeline CI/CD; "
  "không bao gồm ứng dụng di động native, đồng bộ hai chiều kiểu desktop client và thanh toán.")
H2("4. Phương pháp thực hiện")
P("Đề tài áp dụng phương pháp nghiên cứu tài liệu chính thức (AWS S3 User Guide, Spring Boot Reference, Docker, GitHub Actions, Terraform), phân tích yêu cầu "
  "và mô hình hóa bằng UML (use case, ERD, class, activity, sequence, state), phát triển lặp kèm kiểm thử tự động (unit, API với MockMvc, integration với Testcontainers) "
  "và triển khai thử nghiệm trên môi trường AWS thật để phát hiện các lỗi chỉ xuất hiện ở môi trường thực.")
H2("5. Bố cục của báo cáo")
P("Báo cáo chỉ gồm ba chương: **Chương 1** trình bày cơ sở lý thuyết và công nghệ sử dụng; **Chương 2** phân tích và thiết kế hệ thống (use case, ERD, class, "
  "activity, sequence, state, bảo mật, dữ liệu, API); **Chương 3** trình bày quá trình xây dựng và triển khai (mã nguồn, giao diện, container, CI/CD, hạ tầng AWS, "
  "giám sát, kiểm thử, sự cố và bài học). Cuối báo cáo là phần Kết luận, Tài liệu tham khảo.")
H2("6. Phân công công việc của nhóm")
P("Đồ án được thực hiện bởi nhóm ba sinh viên dưới sự hướng dẫn của TS. Hoàng Hữu Đức. Các thành viên cùng thống nhất kiến trúc, review chéo mã nguồn "
  "và cùng tham gia kiểm thử; phân công chính như sau:")
TABLE(["Thành viên", "MSSV", "Vai trò chính"], [
    ["Lê Nhật Huy", "23IT102", "Nhóm trưởng – kiến trúc và backend"],
    ["Huỳnh Quốc Khánh", "[MSSV]", "Hạ tầng và DevOps"],
    ["Nguyễn Văn Hùng", "[MSSV]", "Giao diện, kiểm thử và tài liệu"],
], [6.0, 3.0, 7.0], center_cols=(1,))
TABLE(["Thành viên", "Công việc cụ thể", "Sản phẩm bàn giao"], [
    ["Lê Nhật Huy", "Thiết kế kiến trúc phân lớp và Ports & Adapters; Spring Boot API (Auth, File, Folder, Share, Me); tầng lưu trữ S3/Local; bảo mật JWT, BCrypt, CSP; thiết kế CSDL và migration Flyway",
     "Mã nguồn backend, V1__init.sql, tài liệu OpenAPI; Chương 2 (phân tích và thiết kế)"],
    ["Huỳnh Quốc Khánh", "Dockerfile nhiều giai đoạn, Docker Compose; pipeline GitHub Actions (test, image, Trivy, deploy, smoke test); Terraform (S3, IAM, EC2, SG, EIP); triển khai AWS; Prometheus và Grafana",
     "Dockerfile, docker-compose*.yml, ci-cd.yml, deploy/terraform, deploy/monitoring; mục 3.4 – 3.7 của Chương 3"],
    ["Nguyễn Văn Hùng", "Giao diện web (đăng nhập, quản lý file, xem trước, chia sẻ, sáng/tối, responsive); bộ kiểm thử (JUnit, MockMvc, Testcontainers); chụp màn hình, soạn slide và hoàn thiện báo cáo",
     "static/ (HTML, CSS, JS), src/test, slide và báo cáo; Mở đầu, Chương 1, mục 3.1 – 3.3 và 3.8 của Chương 3"],
], [3.2, 8.0, 4.8], size=11.5, spacer=False)

# ================================================================= CHUONG 1
H1("CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ SỬ DỤNG", 1)
H2("1.1. Điện toán đám mây")
P("Theo định nghĩa của NIST (SP 800-145), điện toán đám mây là mô hình cho phép truy cập qua mạng, theo yêu cầu, tới một tập tài nguyên tính toán dùng chung "
  "có thể cấu hình (mạng, máy chủ, lưu trữ, ứng dụng, dịch vụ), được cấp phát và giải phóng nhanh chóng với nỗ lực quản lý tối thiểu. Năm đặc trưng cốt lõi gồm: "
  "tự phục vụ theo nhu cầu, truy cập mạng rộng rãi, gộp tài nguyên, co giãn nhanh và dịch vụ đo lường được.")
TABLE(["Mô hình", "Nhà cung cấp quản lý", "Áp dụng trong đồ án"], [
    ["IaaS", "Phần cứng, ảo hóa, mạng", "Amazon EC2, EBS, VPC, Elastic IP"],
    ["PaaS / dịch vụ quản lý", "Hệ điều hành, runtime, dịch vụ", "Amazon S3 (object storage), GHCR, GitHub Actions"],
    ["SaaS", "Toàn bộ ứng dụng", "Nimbus Drive cung cấp cho người dùng cuối dưới dạng SaaS"],
], [3.6, 5.2, 7.2])
H2("1.2. Lưu trữ đối tượng và giao thức Amazon S3")
P("Lưu trữ đối tượng tổ chức dữ liệu thành các **object** nằm phẳng trong **bucket**; mỗi object gồm dữ liệu, metadata và một **key** duy nhất. Khác với file system "
  "phân cấp hay block storage, object storage truy cập qua HTTP API, mở rộng ngang dễ dàng và có độ bền rất cao (Amazon S3 thiết kế cho độ bền 99,999999999%).")
TABLE(["Tiêu chí", "Block storage (EBS)", "File storage (EFS/NFS)", "Object storage (S3)"], [
    ["Đơn vị dữ liệu", "Khối gắn như ổ đĩa", "File trong cây thư mục", "Object = dữ liệu + metadata + key"],
    ["Truy cập", "Qua hệ điều hành 1 máy", "NFS/SMB, nhiều máy", "HTTP API, mọi nơi"],
    ["Khả năng mở rộng", "Theo dung lượng ổ", "Lớn nhưng có trần", "Gần như vô hạn"],
    ["Chi phí / GB", "Cao", "Trung bình – cao", "Thấp"],
    ["Phù hợp", "CSDL, hệ điều hành", "Dùng chung nhiều máy", "File người dùng, sao lưu, media"],
], [3.2, 4.0, 4.2, 4.6], size=11.5)
P("Mọi request S3 được ký bằng **AWS Signature Version 4 (SigV4)**. **Presigned URL** là URL đã được ký sẵn kèm thời hạn, cho phép bên thứ ba (ví dụ trình duyệt) "
  "tải trực tiếp object mà không cần credential, giúp giảm tải cho máy chủ ứng dụng. Từ tháng 12/2020 Amazon S3 đảm bảo **strong read-after-write consistency** "
  "nên ứng dụng đọc được ngay sau khi ghi.")
TABLE(["Khái niệm", "Ý nghĩa", "Áp dụng trong Nimbus Drive"], [
    ["Bucket", "Thùng chứa tên duy nhất toàn cầu, gắn với một region", "1 bucket: nimbus-files-<hậu tố ngẫu nhiên>"],
    ["Object key", "Tên phẳng của object trong bucket", "owner/<uuid>, không chứa tên file gốc"],
    ["Versioning", "Giữ nhiều phiên bản của cùng một key", "Bật; lifecycle xóa bản cũ sau 30 ngày"],
    ["SSE-S3", "Mã hóa phía server AES-256", "Bật mặc định bằng Terraform"],
    ["Block Public Access", "Chặn mọi cấu hình công khai", "Bật cả 4 cờ; chỉ truy cập qua IAM hoặc presigned URL"],
    ["Presigned URL", "URL ký sẵn, tự hết hạn", "Tải file trong 15 phút"],
    ["Lifecycle, CORS", "Tự dọn dữ liệu; cho phép trình duyệt gọi S3", "Hủy multipart dở sau 7 ngày; cho phép GET/HEAD"],
], [3.2, 6.0, 6.8], size=11.5)
P("Trong quá trình thực hiện, nhóm ghi nhận **MinIO bản cộng đồng đã ngừng phát hành bản dựng sẵn** (trang tải về trả mã 410 Gone). Vì vậy đồ án chọn "
  "**SeaweedFS** (giấy phép Apache 2.0, vẫn được duy trì) làm S3 server tự host; nhờ thiết kế trừu tượng hóa, thay đổi này không ảnh hưởng mã nghiệp vụ.")
H2("1.3. Kiến trúc ứng dụng phân lớp và mẫu Ports & Adapters")
P("Ứng dụng được tổ chức theo ba lớp: **Controller** (REST, kiểm tra đầu vào) → **Service** (nghiệp vụ, kiểm tra quyền sở hữu, quota, transaction) → **Repository** "
  "(Spring Data JPA). Riêng tầng lưu trữ áp dụng mẫu **Ports & Adapters**: nghiệp vụ chỉ phụ thuộc interface ObjectStorage (port); các adapter cụ thể "
  "(S3ObjectStorage, LocalObjectStorage) được chọn qua cấu hình. Đây là cơ sở để đổi nhà cung cấp lưu trữ mà không sửa mã nghiệp vụ.")
FIG(os.path.join(FIGDIR, "architecture.png"), "Kiến trúc tổng thể hệ thống Nimbus Drive", 15.5)
FIG(os.path.join(FIGDIR, "layers.png"), "Kiến trúc phân lớp và mẫu Ports & Adapters cho tầng lưu trữ", 14.5)
H2("1.4. Java 21 và Spring Boot")
P("**Spring Boot 3.5** cung cấp cơ chế tự cấu hình, nhúng sẵn Tomcat và hệ sinh thái các module được sử dụng trong đồ án: Spring Web (REST), "
  "Spring Security (xác thực, CSP), Spring Data JPA (truy cập dữ liệu), Bean Validation (kiểm tra đầu vào), Actuator (health, metrics) và springdoc-openapi "
  "(Swagger UI). Cấu hình hoàn toàn bằng biến môi trường theo nguyên tắc **12-factor** nên cùng một image chạy được ở nhiều môi trường. "
  "Ngôn ngữ Java 21 (LTS) mang lại record, switch expression và hiệu năng JVM tốt cho dịch vụ chạy lâu dài trong container.")
H2("1.5. PostgreSQL, JPA và Flyway")
P("**PostgreSQL 16** lưu metadata gồm người dùng, thư mục, file và link chia sẻ. **Hibernate/JPA** ánh xạ đối tượng – quan hệ; ddl-auto đặt là none để Hibernate không "
  "tự thay đổi schema ở production. **Flyway** quản lý schema bằng các script SQL đánh số phiên bản (V1__init.sql), ghi lịch sử vào bảng flyway_schema_history; "
  "cùng một script chạy được trên PostgreSQL (production) và H2 chế độ PostgreSQL (dev/test).")
H2("1.6. Xác thực JWT và băm mật khẩu BCrypt")
P("**JSON Web Token (RFC 7519)** gồm header, payload (sub, iat, exp) và chữ ký HMAC mã hóa Base64URL. Server không lưu phiên: mỗi request mang theo token, "
  "server kiểm tra chữ ký và thời hạn rồi tin vào claim bên trong. Ưu điểm là **stateless**, dễ chạy nhiều instance; nhược điểm là khó thu hồi token trước hạn. "
  "**BCrypt** là hàm băm mật khẩu thích ứng có muối ngẫu nhiên và tham số chi phí làm phép băm chậm có chủ đích, gây khó cho việc dò mật khẩu bằng GPU.")
H2("1.7. Docker và Docker Compose")
P("Container đóng gói ứng dụng cùng thư viện phụ thuộc thành **image** bất biến, chạy cô lập trên nhân hệ điều hành dùng chung nhờ namespaces và cgroups. "
  "So với máy ảo, container khởi động nhanh, nhẹ và đảm bảo “build once, run anywhere”. **Docker Compose** mô tả hệ thống nhiều container (app, database, storage, proxy, "
  "giám sát) trong một file YAML, khai báo mạng, volume, healthcheck và thứ tự phụ thuộc.")
H2("1.8. CI/CD với GitHub Actions")
P("**CI** (Continuous Integration) tự động build và kiểm thử mỗi khi có thay đổi mã nguồn để phát hiện lỗi sớm. **CD** (Continuous Delivery/Deployment) tự động "
  "đóng gói và đưa phiên bản đã kiểm thử lên môi trường chạy thật. GitHub Actions cung cấp runner được quản lý, định nghĩa pipeline bằng YAML theo sự kiện "
  "(push, pull request) và tích hợp sẵn registry **GHCR** để lưu image.")
H2("1.9. Terraform và hạ tầng AWS")
P("**Infrastructure as Code** mô tả hạ tầng bằng mã nguồn có thể review, version và tái tạo. **Terraform** dùng ngôn ngữ khai báo HCL, so sánh trạng thái mong muốn "
  "với trạng thái thực tế để lập kế hoạch (plan) và áp dụng (apply). Các dịch vụ AWS sử dụng gồm **S3** (lưu file), **IAM** (cấp quyền tối thiểu cho ứng dụng qua instance profile), "
  "**EC2** (máy chủ chạy Docker Compose), **EBS** (ổ đĩa mã hóa), **Security Group** và **Elastic IP**.")
H2("1.10. Giám sát với Actuator, Prometheus và Grafana")
P("**Spring Boot Actuator** cung cấp /actuator/health (kèm liveness/readiness) và /actuator/prometheus. **Micrometer** chuẩn hóa metric; **Prometheus** thu thập theo mô hình "
  "pull (scrape định kỳ), **Grafana** truy vấn bằng PromQL để vẽ biểu đồ (số request, độ trễ phân vị 95, heap JVM, kết nối pool, số file đã tải lên).")
H2("1.11. Kiểm thử tự động")
P("Đồ án áp dụng ba tầng kiểm thử: **unit test** (JUnit 5) cho các hàm thuần; **API test** với MockMvc và cơ sở dữ liệu H2 cho luồng nghiệp vụ đầy đủ; "
  "**integration test** với **Testcontainers** – khởi chạy PostgreSQL và SeaweedFS thật bằng Docker ngay trong bài test, loại bỏ tình trạng “chạy được trên máy tôi” do dùng mock "
  "khác dịch vụ thật. **JaCoCo** đo độ phủ dòng lệnh.")
H2("1.12. An toàn thông tin ứng dụng web")
P("Đồ án tham chiếu **OWASP Top 10** và File Upload Cheat Sheet: kiểm soát truy cập (chống IDOR), chống XSS bằng **Content Security Policy** và không phục vụ inline "
  "nội dung HTML/SVG do người dùng tải lên, chống path traversal khi xử lý tên file, giới hạn tần suất đăng nhập, mã hóa dữ liệu lưu trữ và nguyên tắc **quyền tối thiểu** (least privilege) "
  "cho IAM. Các biện pháp cụ thể được trình bày ở mục 2.6.")

# ================================================================= CHUONG 2
H1("PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG", 2)
H2("2.1. Phân tích yêu cầu chức năng (Biểu đồ Use Case)")
H3("2.1.1. Biểu đồ Use Case tổng quát")
P("Hệ thống có ba tác nhân: **Người dùng** (đã đăng nhập) quản lý file và thư mục của mình; **Khách** (có link chia sẻ) chỉ xem thông tin và tải file được chia sẻ; "
  "**DevOps** triển khai và giám sát hệ thống.")
FIG(os.path.join(FIGDIR, "usecase.png"), "Biểu đồ Use Case tổng quát", 14.5)
H3("2.1.2. Yêu cầu chức năng và phi chức năng")
TABLE(["Mã", "Chức năng", "Mô tả"], [
    ["F01", "Đăng ký / đăng nhập", "Tên đăng nhập 3–50 ký tự [A-Za-z0-9._-], mật khẩu ≥ 6 ký tự; trả JWT hạn 24 giờ"],
    ["F02", "Upload file", "Kéo-thả hoặc chọn nhiều file, hiển thị tiến độ; giới hạn 100 MB/file, kiểm tra quota"],
    ["F03", "Tải xuống / xem trước", "Xem ảnh, PDF, video, audio, văn bản/mã nguồn trên trình duyệt"],
    ["F04", "Quản lý thư mục", "Tạo, đổi tên, xóa đệ quy, thư mục lồng nhau, breadcrumb, di chuyển file"],
    ["F05", "Tổ chức", "Đổi tên, gắn sao, mục Gần đây, tìm kiếm theo tên trên toàn kho"],
    ["F06", "Chia sẻ", "Tạo link công khai có thời hạn, đếm lượt tải, thu hồi; trang tải cho khách"],
    ["F07", "Presigned URL", "Sinh URL S3 ký sẵn 15 phút để tải trực tiếp từ object storage"],
    ["F08", "Dung lượng", "Hiển thị dung lượng đã dùng / quota và phân bố theo loại file"],
], [1.4, 3.8, 10.8], center_cols=(0,))
BUL([
    "**Bảo mật:** mật khẩu BCrypt; JWT; khóa tạm sau 5 lần đăng nhập sai; người dùng chỉ truy cập tài nguyên của mình (trả 404 thay vì 403); CSP; không phục vụ inline HTML/SVG.",
    "**Di chuyển (portability):** chạy với AWS S3 hoặc S3-compatible bất kỳ; cấu hình hoàn toàn qua biến môi trường.",
    "**Quan sát:** health/liveness/readiness, metrics Prometheus, metric nghiệp vụ (số file, dung lượng upload).",
    "**Tin cậy:** migration có phiên bản; không để object mồ côi khi lỗi; tự thử lại khi storage khởi động chậm; graceful shutdown.",
    "**Khả dụng giao diện:** responsive trên điện thoại, chế độ sáng/tối, thông báo lỗi tiếng Việt rõ ràng.",
])
H3("2.1.3. Đặc tả luồng Use Case trọng tâm")
TABLE(["Mã", "Use Case", "Tác nhân", "Tiền điều kiện", "Kết quả"], [
    ["UC1", "Đăng nhập", "Người dùng", "Có tài khoản", "Nhận JWT; sai 5 lần → khóa 5 phút (429)"],
    ["UC2", "Upload file", "Người dùng", "Đã đăng nhập, thư mục đích thuộc mình", "File lưu trên S3 + metadata trong DB; quá quota → 413"],
    ["UC3", "Xem trước / tải file", "Người dùng", "File thuộc về mình", "Nội dung hiển thị inline hoặc tải về; HTML/SVG bị ép tải"],
    ["UC4", "Quản lý thư mục", "Người dùng", "Đã đăng nhập", "Tạo/đổi tên/di chuyển/xóa đệ quy thư mục"],
    ["UC5", "Chia sẻ file", "Người dùng", "Là chủ file", "Tạo link có hạn 1 giờ … 30 ngày hoặc vô hạn; thu hồi được"],
    ["UC6", "Tải file qua link", "Khách", "Link còn hiệu lực", "Tải file không cần đăng nhập; tăng download_count"],
    ["UC7", "Triển khai và giám sát", "DevOps", "Có quyền AWS và GitHub", "Pipeline tự deploy; dashboard Grafana"],
], [1.2, 3.0, 2.4, 4.0, 5.4], size=11.5, center_cols=(0,))

H2("2.2. Phân tích cấu trúc hệ thống (ERD và Biểu đồ lớp)")
H3("2.2.1. Mô hình thực thể - liên kết dữ liệu")
FIG(os.path.join(FIGDIR, "erd.png"), "Biểu đồ thực thể - liên kết dữ liệu (ERD)", 15)
TABLE(["Thực thể", "Thuộc tính quan trọng", "Ý nghĩa nghiệp vụ"], [
    ["users", "username (UNIQUE), password_hash, quota_bytes", "Tài khoản và hạn mức dung lượng mỗi người"],
    ["folders", "parent_id (tự tham chiếu, CASCADE), owner", "Cây thư mục ảo của từng người dùng"],
    ["files", "object_key (UNIQUE), size, content_type, folder_id, starred", "Metadata file, ánh xạ tới object trên S3"],
    ["share_links", "token (UNIQUE), file_id (CASCADE), expires_at, download_count", "Link chia sẻ công khai có hạn và đếm lượt tải"],
], [3.0, 6.6, 6.4])
P("Thư mục là **thư mục ảo** chỉ tồn tại trong cơ sở dữ liệu; object trên S3 được đặt key phẳng dạng owner/uuid nên đổi tên hay di chuyển thư mục không cần sao chép dữ liệu "
  "trên storage. Index (owner, parent_id) và (owner, folder_id) phục vụ truy vấn danh sách nhanh.")
H3("2.2.2. Biểu đồ lớp và trách nhiệm đối tượng")
FIG(os.path.join(FIGDIR, "class_diagram.png"), "Biểu đồ lớp của các thực thể, dịch vụ và tầng lưu trữ", 15.5)
P("Bốn lớp thực thể (AppUser, Folder, FileMeta, ShareLink) ánh xạ trực tiếp tới bốn bảng. Mỗi dịch vụ chịu trách nhiệm một nhóm nghiệp vụ: FileService xử lý upload/tải/di chuyển/xóa và kiểm tra "
  "quota; FolderService quản lý cây thư mục; ShareService quản lý link chia sẻ; LoginAttemptService chống dò mật khẩu. Chỉ FileService làm việc với interface ObjectStorage, "
  "các dịch vụ khác đi qua FileService để bảo đảm mọi thao tác trên dữ liệu đều kiểm tra quyền sở hữu.")

H2("2.3. Phân tích luồng hoạt động (Biểu đồ Activity)")
H3("2.3.1. Hoạt động upload file")
FIG(os.path.join(FIGDIR, "activity_upload.png"), "Hoạt động upload file", 11.0)
P("Luồng upload kiểm tra tuần tự: JWT, tính hợp lệ của file và thư mục, quota; sau đó ghi object lên S3 **trước**, ghi metadata vào PostgreSQL **sau**. Nếu ghi DB thất bại, "
  "object vừa ghi bị xóa để không để lại dữ liệu mồ côi.")
H3("2.3.2. Hoạt động tải file qua link chia sẻ")
FIG(os.path.join(FIGDIR, "activity_share.png"), "Hoạt động khách tải file qua link chia sẻ", 11.0)

H2("2.4. Phân tích giao tiếp tương tác (Biểu đồ tuần tự)")
H3("2.4.1. Tuần tự upload file và tải trực tiếp bằng presigned URL")
FIG(os.path.join(FIGDIR, "sequence.png"), "Tuần tự upload file và tải trực tiếp bằng presigned URL", 15.5)
P("Khi xóa, metadata được xóa trong transaction và object chỉ bị xóa **sau khi commit** thành công (TransactionSynchronization.afterCommit) – tránh trường hợp mất dữ liệu thật "
  "nhưng metadata vẫn còn.")
H3("2.4.2. Tuần tự xác thực JWT")
FIG(os.path.join(FIGDIR, "auth_flow.png"), "Tuần tự đăng nhập và gọi API bằng Bearer token", 15.5)
P("Sau khi đăng nhập, JwtService ký token với khóa lấy từ biến môi trường JWT_SECRET. Với mỗi request, JwtAuthFilter xác minh chữ ký và thời hạn rồi đặt tên người dùng làm principal; "
  "mọi service nhận tên này làm tham số owner nên không thể truy vấn dữ liệu của người khác ngay cả khi client gửi sai id.")

H2("2.5. Phân tích vòng đời đối tượng (Biểu đồ Trạng thái)")
H3("2.5.1. Vòng đời link chia sẻ")
FIG(os.path.join(FIGDIR, "share_state.png"), "Các trạng thái của link chia sẻ công khai", 14.5)
P("Link công khai là ngoại lệ duy nhất của nguyên tắc “mọi thứ yêu cầu đăng nhập”, nên được thiết kế chặt: token 192 bit không thể đoán, có thời hạn tùy chọn, thu hồi được bất cứ lúc nào "
  "và trang công khai chỉ trả thông tin tối thiểu. Hết hạn trả 410; đã thu hồi hoặc file bị xóa trả 404.")
H3("2.5.2. Vòng đời trạng thái khóa đăng nhập")
FIG(os.path.join(FIGDIR, "state_login.png"), "Trạng thái của bộ đếm đăng nhập sai", 14.5)

H2("2.6. Thiết kế dữ liệu, API và bảo mật")
H3("2.6.1. Ma trận quyền và nguyên tắc phân tách trách nhiệm")
TABLE(["Vai trò", "Quyền chính", "Giới hạn"], [
    ["Khách (không đăng nhập)", "Đăng ký, đăng nhập; xem và tải file qua link còn hiệu lực; xem health, Swagger", "Không truy cập /api/files, /api/folders, /api/me, /api/shares"],
    ["Người dùng", "Toàn quyền với file, thư mục, link chia sẻ của chính mình", "Tài nguyên người khác trả 404; không vượt quota 1 GB và 100 MB/file"],
    ["Ứng dụng (IAM role)", "s3:Get/Put/DeleteObject trên đúng 1 bucket", "Không truy cập dịch vụ AWS khác; không có access key lưu trong mã"],
    ["Pipeline CI/CD", "Đẩy image lên GHCR; SSH deploy vào EC2", "Deploy chỉ trên nhánh main và khi DEPLOY_ENABLED=true"],
], [3.8, 6.2, 6.0], size=11.5)
H3("2.6.2. Luồng bảo mật và kiểm soát dữ liệu")
FIG(os.path.join(FIGDIR, "defense.png"), "Mô hình phòng thủ nhiều lớp (defense in depth)", 14.5)
TABLE(["Mối đe dọa", "Biện pháp"], [
    ["Lộ mật khẩu", "BCrypt; không bao giờ trả về hash"],
    ["Dò mật khẩu (brute force)", "LoginAttemptService khóa 5 phút sau 5 lần sai liên tiếp (HTTP 429)"],
    ["Truy cập trái phép (IDOR)", "Mọi truy vấn lọc theo owner; tài nguyên người khác → 404"],
    ["XSS qua file tải lên", "Chỉ inline ảnh raster/PDF/text/video/audio; HTML, SVG… ép tải về; header CSP sandbox trên response file"],
    ["XSS trên giao diện", "CSP script-src 'self', không inline script/handler; escape mọi dữ liệu khi render"],
    ["Path traversal", "Làm sạch tên file (bỏ đường dẫn, ký tự điều khiển); LocalObjectStorage kiểm tra key nằm trong thư mục gốc"],
    ["Đoán link chia sẻ", "Token 24 byte SecureRandom (192 bit), Base64URL; có thời hạn và thu hồi được"],
    ["Lộ credential S3 trên AWS", "IAM instance profile, không lưu access key; IMDSv2 bắt buộc; policy chỉ Get/Put/Delete trên 1 bucket"],
    ["Lộ dữ liệu trên S3", "Block Public Access, mã hóa SSE-S3, versioning, BucketOwnerEnforced"],
    ["Nghe lén", "HTTPS qua Caddy (Let’s Encrypt) khi có tên miền; app chỉ lắng nghe 127.0.0.1 trên EC2"],
], [4.6, 11.4], size=11.5)
H3("2.6.3. Từ điển dữ liệu rút gọn")
TABLE(["Cột", "Kiểu", "Ràng buộc", "Ý nghĩa"], [
    ["users.username", "VARCHAR(50)", "NOT NULL, UNIQUE", "Định danh owner ở các bảng khác"],
    ["users.password_hash", "VARCHAR(100)", "NOT NULL", "Chuỗi băm BCrypt (60 ký tự)"],
    ["users.quota_bytes", "BIGINT", "NOT NULL", "Hạn mức, mặc định 1 GB"],
    ["folders.parent_id", "UUID", "FK, ON DELETE CASCADE", "NULL = thư mục gốc"],
    ["files.object_key", "VARCHAR(255)", "NOT NULL, UNIQUE", "Khóa object trên S3: owner/<uuid>"],
    ["files.size", "BIGINT", "NOT NULL", "Số byte; cộng dồn để kiểm tra quota"],
    ["files.content_type", "VARCHAR(255)", "NULL được", "MIME; suy từ đuôi file nếu client gửi octet-stream"],
    ["share_links.token", "VARCHAR(64)", "NOT NULL, UNIQUE", "24 byte ngẫu nhiên Base64URL"],
    ["share_links.expires_at", "TIMESTAMPTZ", "NULL được", "NULL = không hết hạn"],
    ["share_links.download_count", "INT", "DEFAULT 0", "Số lượt khách đã tải"],
], [4.2, 2.6, 4.2, 5.0], size=11.5)
H3("2.6.4. Thiết kế API")
TABLE(["Method", "Endpoint", "Mô tả"], [
    ["POST", "/api/auth/register, /api/auth/login", "Đăng ký / đăng nhập, trả JWT"],
    ["GET", "/api/me", "Hồ sơ, dung lượng, thống kê theo loại"],
    ["GET", "/api/files?folderId=&q=&view=", "Liệt kê theo thư mục, tìm kiếm, recent/starred"],
    ["POST", "/api/files (multipart)", "Upload file vào thư mục"],
    ["GET", "/api/files/{id}/download?inline=", "Tải hoặc xem trước"],
    ["GET", "/api/files/{id}/presign", "Presigned URL S3 (15 phút); 501 nếu backend local"],
    ["PATCH, POST, PUT, DELETE", "/api/files/{id}, /move, /star", "Đổi tên, di chuyển, gắn sao, xóa"],
    ["GET, POST, PATCH, DELETE", "/api/folders, /api/folders/{id}/path", "Quản lý thư mục, breadcrumb"],
    ["POST", "/api/files/{id}/shares", "Tạo link chia sẻ có thời hạn"],
    ["GET, DELETE", "/api/shares, /api/shares/{id}", "Danh sách / thu hồi link"],
    ["GET", "/api/public/shares/{token}[/download]", "Công khai: thông tin và tải file"],
], [3.8, 6.4, 5.8], size=11.5)
P("Lỗi được trả về theo chuẩn **RFC 7807 Problem Details** (application/problem+json) với thông điệp tiếng Việt:")
TABLE(["Mã", "Khi nào", "Ví dụ"], [
    ["201 / 204", "Tạo mới / xóa thành công", "POST /api/files; DELETE /api/files/{id}"],
    ["400", "Dữ liệu không hợp lệ, file rỗng", "Mật khẩu ngắn hơn 6 ký tự"],
    ["401", "Thiếu/sai/hết hạn JWT hoặc sai mật khẩu", "Gọi /api/me không có Authorization"],
    ["404", "Không tồn tại hoặc không thuộc về người dùng", "File của người khác; link đã thu hồi"],
    ["409", "Trùng tài khoản", "Đăng ký username đã tồn tại"],
    ["410", "Link chia sẻ hết hạn", "Khách mở link sau expires_at"],
    ["413", "Vượt quota hoặc quá kích thước", "Upload khi đã dùng hết 1 GB; file > 100 MB"],
    ["429", "Đăng nhập sai quá nhiều lần", "Lần sai thứ 5 → khóa 5 phút"],
    ["502", "Không kết nối được object storage", "SeaweedFS/S3 chưa sẵn sàng"],
], [2.4, 6.4, 7.2], size=11.5)
H3("2.6.5. Quy tắc nghiệp vụ và ràng buộc")
BUL([
    "Tên đăng nhập 3–50 ký tự gồm chữ, số, dấu . _ -; mật khẩu 6–100 ký tự.",
    "Dung lượng đã dùng + dung lượng file mới không được vượt quota của người dùng (mặc định 1 GB); mỗi file tối đa 100 MB.",
    "Thư mục đích khi upload/di chuyển phải thuộc về chính người dùng; xóa thư mục sẽ xóa đệ quy thư mục con và file bên trong.",
    "Object key luôn có dạng owner/<uuid>; tên file gốc chỉ để hiển thị và đã được làm sạch.",
    "Link chia sẻ có token duy nhất, hạn 1 giờ, 1 ngày, 7 ngày, 30 ngày hoặc không hết hạn; xóa file thì link bị xóa theo.",
    "Thứ tự ghi: upload ghi S3 trước rồi DB; xóa commit DB trước rồi mới xóa object trên S3.",
])
H3("2.6.6. Các quyết định thiết kế quan trọng")
TABLE(["Vấn đề", "Phương án chọn", "Lý do", "Đánh đổi"], [
    ["Nơi lưu nội dung file", "Object storage chuẩn S3", "Rẻ, bền, mở rộng; có presigned URL", "Độ trễ cao hơn ổ đĩa cục bộ"],
    ["Cấu trúc thư mục", "Thư mục ảo trong PostgreSQL", "Đổi tên/di chuyển không copy dữ liệu", "Xóa đệ quy xử lý ở tầng service"],
    ["Xác thực", "JWT stateless", "Không cần session store", "Khó thu hồi trước hạn"],
    ["Tài nguyên người khác", "Trả 404 thay vì 403", "Không lộ sự tồn tại", "Khó phân biệt lỗi khi debug"],
    ["Quản lý schema", "Flyway, ddl-auto = none", "Schema có phiên bản", "Phải viết SQL thủ công"],
    ["Frontend", "JavaScript thuần", "CSP chặt, dễ triển khai, ít phụ thuộc", "Mã giao diện dài hơn dùng framework"],
    ["Hạ tầng AWS", "1 EC2 + S3 bằng Terraform", "Đơn giản, chi phí thấp", "Không Multi-AZ, DB là điểm lỗi đơn"],
    ["Thứ tự ghi", "S3 trước DB; xóa DB trước S3", "Không có metadata trỏ tới object không tồn tại", "Có thể sót object mồ côi nếu app sập"],
], [3.0, 3.8, 5.0, 4.2], size=11, spacer=False)

# ================================================================= CHUONG 3
H1("XÂY DỰNG VÀ TRIỂN KHAI ỨNG DỤNG", 3)
H2("3.1. Cấu trúc hiện thực")
CODE("""cloud-file-storage/
├── src/main/java/com/cloudfs/
│   ├── config/        StorageConfig (S3Client, S3Presigner), OpenApiConfig
│   ├── controller/    Auth, Me, File, Folder, Share
│   ├── service/       FileService, FolderService, ShareService, LoginAttemptService
│   ├── storage/       ObjectStorage, S3ObjectStorage, LocalObjectStorage
│   ├── security/      JwtService, JwtAuthFilter, SecurityConfig
│   └── web/           ApiExceptionHandler (RFC 7807)
├── src/main/resources/  db/migration/V1__init.sql, static/ (index, app, share .html, css/, js/)
├── src/test/          ApiFlowTest, UnitTests, JwtServiceTest, *IT (Testcontainers)
├── deploy/            seaweedfs/, caddy/, monitoring/, terraform/
├── Dockerfile, docker-compose.yml, docker-compose.aws.yml
└── .github/workflows/ci-cd.yml""")
H3("3.1.1. Tầng lưu trữ tương thích S3")
P("StorageConfig tạo S3Client và S3Presigner từ cấu hình. Khi S3_ENDPOINT rỗng, SDK dùng endpoint AWS thật; khi có giá trị, ứng dụng kết nối tới storage tương thích (SeaweedFS) với "
  "path-style addressing. Nếu không khai báo access key, ứng dụng dùng **DefaultCredentialsProvider** – trên EC2 tự lấy credential tạm thời từ IAM role. Khi khởi động, "
  "S3ObjectStorage.ensureBucket() kiểm tra (HeadBucket) và tạo bucket nếu chưa có, thử lại tối đa 10 lần cách nhau 3 giây để chịu được việc storage khởi động chậm hơn ứng dụng.")
CODE("""public interface ObjectStorage {
    void put(String key, InputStream content, long size, String contentType) throws IOException;
    InputStream get(String key) throws IOException;
    void delete(String key);
    Optional<URL> presignDownload(String key, String fileName, Duration ttl);
    String backendName();
}""")
H3("3.1.2. Thứ tự ghi dữ liệu khi upload và xóa")
P("Do dữ liệu nằm ở hai nơi (S3 và PostgreSQL) và không có giao dịch phân tán, mã nguồn chọn thứ tự thao tác sao cho **lỗi ở bất kỳ bước nào cũng không để lại metadata trỏ tới object không tồn tại**.")
CODE("""// FileService.upload – ghi S3 trước, DB sau, lỗi DB thì xóa object
storage.put(key, in, file.getSize(), type);
try {
    FileMeta meta = files.save(new FileMeta(id, key, name, type, file.getSize(), owner, folderId));
    uploads.increment();                       // metric nghiệp vụ
    return meta;
} catch (RuntimeException e) {
    storage.delete(key);                       // không để object mồ côi
    throw e;
}
// FileService.deleteAll – chỉ xóa object SAU KHI commit DB thành công
TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
    @Override public void afterCommit() { removeObjects.run(); }
});""")
BUL([
    "**Quyền sở hữu:** mọi phương thức service nhận owner từ JWT và gọi findOwned; kết quả không thuộc owner bị coi như không tồn tại (404).",
    "**Quota:** trước khi ghi, hệ thống cộng dồn dung lượng đã dùng và từ chối nếu tổng vượt quota_bytes.",
    "**Tên file:** FileNames.clean cắt phần đường dẫn, loại ký tự điều khiển, từ chối “.” và “..”, giới hạn 255 ký tự; không dùng làm đường dẫn trên storage.",
])
H2("3.2. Các chức năng đã xây dựng")
TABLE(["Chức năng", "Thành phần thực hiện", "Ghi chú"], [
    ["Đăng ký, đăng nhập, khóa tạm", "AuthController, JwtService, LoginAttemptService", "JWT 24 giờ, BCrypt, khóa 5 phút sau 5 lần sai"],
    ["Upload, tải, xem trước", "FileController, FileService, ObjectStorage", "Tiến độ upload, 100 MB/file, quota 1 GB"],
    ["Thư mục lồng nhau", "FolderController, FolderService", "Breadcrumb, kéo-thả, xóa đệ quy"],
    ["Tìm kiếm, gắn sao, gần đây", "FileController (view=recent|starred|all, q=)", "Tìm theo tên không phân biệt hoa thường"],
    ["Chia sẻ link", "ShareController, ShareService", "Hạn 1 giờ … vô hạn, đếm lượt, thu hồi"],
    ["Presigned URL", "FileController /presign, S3Presigner", "Hết hạn 15 phút"],
    ["Hồ sơ và thống kê dung lượng", "MeController", "Phân bố theo loại file"],
    ["Giám sát, tài liệu API", "Actuator, Micrometer, springdoc", "/actuator/prometheus, /swagger-ui.html"],
], [4.4, 6.4, 5.2], size=11.5)
H2("3.3. Giao diện người dùng")
P("Giao diện là SPA viết bằng JavaScript thuần, không cần bước build, được Spring Boot phục vụ dưới dạng tài nguyên tĩnh (khoảng 1.400 dòng HTML/CSS/JS). "
  "Toàn bộ màu sắc là biến CSS nên chế độ tối chỉ cần ghi đè các biến; không có script nhúng trong HTML nên tuân thủ CSP; mọi dữ liệu được escape trước khi render. "
  "Upload dùng XMLHttpRequest để có sự kiện tiến độ; ảnh thu nhỏ và bản xem trước được tải bằng fetch kèm JWT rồi hiển thị qua blob URL.")
shots = [("01-login.png", "Trang đăng nhập / đăng ký"), ("02-dashboard-grid.png", "Trang quản lý file – chế độ lưới"),
         ("03-folder-images.png", "Thư mục ảnh với ảnh thu nhỏ"), ("04-preview.png", "Xem trước ảnh trực tiếp"),
         ("05-list-view.png", "Chế độ danh sách và breadcrumb thư mục lồng nhau"), ("06-context-menu.png", "Menu thao tác trên file"),
         ("07-share-dialog.png", "Hộp thoại tạo link chia sẻ có thời hạn"), ("08-shared-links.png", "Quản lý các link đã chia sẻ"),
         ("09-dark-mode.png", "Giao diện tối (dark mode)"), ("10-public-share.png", "Trang tải file công khai cho khách"),
         ("11-swagger.png", "Tài liệu API Swagger UI")]
for f, c in shots:
    FIG(os.path.join(SHOT, f), c, 14.5)
FIG(os.path.join(SHOT, "12-mobile.png"), "Giao diện trên điện thoại", 6.2)

H2("3.4. Container hóa")
H3("3.4.1. Dockerfile nhiều giai đoạn")
CODE("""FROM maven:3.9-eclipse-temurin-21 AS build
RUN --mount=type=cache,target=/root/.m2 mvn -B -q dependency:go-offline
RUN --mount=type=cache,target=/root/.m2 mvn -B -q package -DskipTests \\
    && java -Djarmode=tools -jar target/*.jar extract --layers --launcher --destination extracted

FROM eclipse-temurin:21-jre
RUN useradd --system --uid 10001 appuser
COPY --from=build /workspace/extracted/dependencies/ ./
COPY --from=build /workspace/extracted/application/ ./
USER appuser
HEALTHCHECK CMD curl -fs http://localhost:8080/actuator/health/liveness || exit 1
ENTRYPOINT ["sh","-c","exec java $JAVA_OPTS org.springframework.boot.loader.launch.JarLauncher"]""")
BUL([
    "Giai đoạn build dùng JDK + Maven; image chạy chỉ chứa JRE → nhỏ gọn, ít bề mặt tấn công; có cập nhật bản vá hệ điều hành (apt upgrade).",
    "Jar được tách **layer** (dependencies, loader, application): khi chỉ sửa mã, Docker chỉ build lại layer application.",
    "Chạy bằng user thường (UID 10001), có HEALTHCHECK, JVM giới hạn theo bộ nhớ container (MaxRAMPercentage=75, giới hạn 768 MB).",
])
H3("3.4.2. Docker Compose và cấu hình")
TABLE(["Service", "Image", "Vai trò"], [
    ["postgres", "postgres:16-alpine", "CSDL metadata, volume pgdata, healthcheck pg_isready"],
    ["seaweedfs", "chrislusf/seaweedfs:4.52", "S3 server tự host, cổng 8333"],
    ["app", "nimbus-drive (build từ Dockerfile)", "Spring Boot; chờ postgres và seaweedfs healthy"],
    ["prometheus, grafana", "profile monitoring", "Thu thập và hiển thị metrics, dashboard provision sẵn"],
    ["caddy", "profile proxy", "Reverse proxy HTTPS tự động, chặn public /actuator/prometheus"],
], [3.2, 5.2, 7.6], size=11.5)
P("File docker-compose.aws.yml ghi đè cho môi trường AWS: tắt SeaweedFS, để trống endpoint và access key (dùng Amazon S3 thật qua IAM role) và chỉ mở cổng app trên 127.0.0.1 "
  "để mọi truy cập bên ngoài phải đi qua Caddy.")
TABLE(["Biến", "Mặc định", "Ý nghĩa"], [
    ["S3_ENDPOINT", "http://localhost:8333", "Để trống = Amazon S3 thật; có giá trị = S3 tự host"],
    ["S3_ACCESS_KEY / S3_SECRET_KEY", "nimbus…", "Để trống trên AWS → dùng IAM instance profile"],
    ["S3_PATH_STYLE", "true", "true cho SeaweedFS/MinIO; false cho Amazon S3"],
    ["S3_PUBLIC_ENDPOINT", "= S3_ENDPOINT", "Địa chỉ trình duyệt truy cập được, dùng ký presigned URL"],
    ["STORAGE_TYPE", "s3", "s3 hoặc local (chỉ dev)"],
    ["JWT_SECRET", "phải đổi", "Khóa ký ≥ 32 ký tự; Terraform sinh ngẫu nhiên"],
    ["DEFAULT_QUOTA_BYTES, MAX_FILE_SIZE", "1 GB, 100 MB", "Hạn mức mỗi người dùng và kích thước tối đa mỗi file"],
], [5.0, 3.8, 7.2], size=11.5)

H2("3.5. Pipeline CI/CD với GitHub Actions")
FIG(os.path.join(FIGDIR, "cicd.png"), "Pipeline CI/CD tự động", 15.5)
TABLE(["Job", "Kích hoạt", "Nội dung"], [
    ["test", "Mọi push và pull request", "mvn verify: unit, API, integration (Testcontainers); lưu báo cáo test và độ phủ JaCoCo"],
    ["image", "Sau test", "Docker Buildx với cache GHA; main thì push GHCR tag latest + sha-<commit>; quét Trivy lỗ hổng HIGH/CRITICAL"],
    ["deploy", "Push main, DEPLOY_ENABLED=true", "SCP file compose lên server, docker compose pull/up đúng commit, smoke test /actuator/health trong 90 giây"],
], [2.2, 4.4, 9.4], size=11.5)
P("Image production gắn tag theo commit nên có thể truy vết và **rollback** bằng cách triển khai lại tag cũ. Pipeline áp dụng một số thực hành an toàn: nhóm concurrency hủy các lần chạy cũ; "
  "action Trivy được ghim theo mã commit; cấp quyền tối thiểu cho từng job (packages: write cho image, packages: read cho deploy); và một bước kiểm tra failsafe-summary.xml có skipped = 0 "
  "để pipeline không báo xanh giả khi integration test bị bỏ qua.")
TABLE(["Loại", "Tên", "Mục đích"], [
    ["Variable", "DEPLOY_ENABLED", "true để bật job deploy; false để chỉ build, test, đẩy image"],
    ["Variable", "APP_URL", "Địa chỉ hiển thị trong Environment production"],
    ["Secret", "DEPLOY_HOST, DEPLOY_USER", "Elastic IP của EC2 và người dùng ubuntu"],
    ["Secret", "DEPLOY_SSH_KEY", "Khóa riêng của key pair EC2; không bao giờ commit vào repo"],
], [2.4, 5.2, 8.4], size=11.5)

H2("3.6. Hạ tầng AWS bằng Terraform")
FIG(os.path.join(FIGDIR, "aws.png"), "Kiến trúc triển khai trên AWS", 15.5)
TABLE(["Tài nguyên", "Cấu hình"], [
    ["aws_s3_bucket + cấu hình", "Block Public Access, SSE-AES256, versioning, lifecycle (xóa bản cũ sau 30 ngày, hủy multipart dở sau 7 ngày), CORS cho presigned GET"],
    ["aws_iam_role / instance_profile", "Chỉ s3:ListBucket trên bucket và s3:Get/Put/DeleteObject trên bucket/*; kèm AmazonSSMManagedInstanceCore"],
    ["aws_security_group", "Mở 80, 443 công khai; 22 theo danh sách CIDR"],
    ["aws_instance", "Ubuntu 24.04, t3.small, IMDSv2 bắt buộc, EBS gp3 mã hóa 20 GB; user_data cài Docker và sinh .env (mật khẩu DB, JWT secret ngẫu nhiên)"],
    ["aws_eip", "Địa chỉ IP tĩnh để trỏ DNS và làm DEPLOY_HOST"],
], [4.6, 11.4], size=11.5)
CODE("""cd deploy/terraform
cp terraform.tfvars.example terraform.tfvars   # key_name, app_image, region
terraform init
terraform apply        # output: public_ip, bucket, app_url""")
P("Các giá trị nhạy cảm (mật khẩu PostgreSQL, JWT_SECRET) được Terraform sinh bằng random_password, nằm trong file .env phân quyền 600 trên EC2 và trong state của Terraform; "
  "vì vậy file terraform.tfstate không được commit.")
H3("3.6.1. Quy trình triển khai, nâng cấp và rollback")
TABLE(["Bước", "Việc cần làm", "Lệnh / nơi thực hiện"], [
    ["1", "Đăng nhập AWS, chuẩn bị key pair EC2", "aws login; tạo key pair trong EC2 console"],
    ["2", "Khai báo biến Terraform", "terraform.tfvars: key_name, app_image, region"],
    ["3", "Tạo hạ tầng (S3, IAM, SG, EC2, EIP)", "terraform init && terraform apply"],
    ["4", "Cấu hình GitHub: secrets, DEPLOY_ENABLED=true", "Repository → Settings → Secrets and variables"],
    ["5", "Đẩy mã lên main để pipeline test, build, deploy", "git push origin main"],
    ["6", "Kiểm tra", "curl http://<Elastic IP>/actuator/health → UP; đăng ký và upload thử"],
], [1.4, 7.0, 7.6], size=11.5, center_cols=(0,))
BUL([
    "**Nâng cấp:** mỗi lần push lên main, job deploy kéo image mới theo tag sha-<commit> và chạy lại docker compose up -d; Flyway tự áp dụng migration mới.",
    "**Rollback:** chạy lại workflow ở commit cũ; dữ liệu không bị ảnh hưởng vì nằm ở volume PostgreSQL và bucket S3.",
    "**Tiết kiệm chi phí:** đặt DEPLOY_ENABLED=false và dừng EC2 khi không dùng; terraform destroy để xóa toàn bộ hạ tầng.",
])
H2("3.7. Giám sát và vận hành")
P("Prometheus scrape mỗi 15 giây qua /actuator/prometheus; endpoint này được Caddy trả 404 với truy cập từ Internet nên chỉ truy cập được trong mạng Docker. Dashboard Grafana "
  "“Nimbus Drive – Overview” được provision tự động khi bật profile monitoring.")
TABLE(["Biểu đồ", "Nguồn metric", "Dùng để"], [
    ["Uptime", "up của job nimbus-drive", "Biết ứng dụng còn sống"],
    ["HTTP requests / s", "http_server_requests_seconds_count", "Lưu lượng truy cập"],
    ["p95 latency", "http_server_requests_seconds_bucket", "Độ trễ phân vị 95"],
    ["5xx (5m)", "http_server_requests, status 5xx", "Tỷ lệ lỗi phía server"],
    ["Files uploaded, Bytes uploaded", "nimbus_files_uploaded, nimbus_files_upload_bytes", "Chỉ số nghiệp vụ"],
    ["JVM heap used", "jvm_memory_used_bytes", "Theo dõi bộ nhớ"],
    ["DB connections (Hikari)", "hikaricp_connections_active", "Phát hiện nghẽn pool kết nối"],
], [4.2, 6.4, 5.4], size=11.5)
H2("3.8. Kiểm thử và đánh giá kết quả")
TABLE(["Bộ test", "Số ca", "Nội dung", "Kết quả"], [
    ["JwtServiceTest", "3", "Sinh/giải mã token, sai khóa, hết hạn", "Đạt"],
    ["UnitTests", "4", "Làm sạch tên file, phân loại file, token chia sẻ, khóa đăng nhập", "Đạt"],
    ["ApiFlowTest (MockMvc + H2)", "11", "Bảo vệ endpoint, validate, trùng tài khoản, khóa đăng nhập, vòng đời file, cô lập người dùng, quota, thư mục đệ quy, chia sẻ, chống XSS, presign, health", "Đạt"],
    ["PostgresMigrationIT", "1", "Flyway + JPA trên PostgreSQL 16 thật", "Đạt (CI)"],
    ["S3ObjectStorageIT", "3", "Put/Get/Delete, presigned URL, tạo bucket idempotent trên SeaweedFS thật", "Đạt (CI)"],
], [4.0, 1.4, 8.2, 2.4], size=11.5, center_cols=(1,))
P("**22/22 ca kiểm thử đạt** trên GitHub Actions; độ phủ dòng lệnh của 18 ca chạy cục bộ đạt khoảng 80% (JaCoCo). Hệ thống đã được triển khai thật bằng terraform apply tại vùng "
  "ap-southeast-2 (Sydney) và kiểm thử đầu cuối qua Internet:")
TABLE(["Kiểm tra trên AWS", "Kết quả"], [
    ["Đăng ký, upload, tải file qua HTTP công khai", "Đạt, nội dung tải về khớp file gốc"],
    ["Object xuất hiện trong bucket Amazon S3", "Đạt, key dạng owner/uuid"],
    ["App truy cập S3 bằng IAM role, không dùng access key", "Đạt"],
    ["Presigned URL tải trực tiếp từ S3", "Đạt"],
    ["Link chia sẻ công khai không cần đăng nhập", "Đạt"],
    ["Xóa file thì object biến mất khỏi S3", "Đạt"],
    ["Gọi API không token / truy cập /actuator/prometheus từ ngoài", "401 / 404 đúng thiết kế"],
], [10.0, 6.0], size=11.5)
H3("3.8.1. Sự cố gặp phải và bài học")
TABLE(["Sự cố", "Nguyên nhân gốc", "Cách khắc phục", "Bài học"], [
    ["Không tải được MinIO", "MinIO community ngừng phát hành bản dựng (410 Gone)", "Chuyển SeaweedFS 4.52, chỉ đổi cấu hình", "Trừu tượng hóa nhà cung cấp bằng chuẩn mở"],
    ["CI xanh nhưng integration test không chạy", "Testcontainers 1.19 không kết nối Docker của runner, bỏ qua 4 ca", "Nâng 1.21.4; thêm bước kiểm tra skipped = 0", "Test bị bỏ qua phải làm pipeline đỏ"],
    ["App trong container không lấy được credential IAM", "IMDSv2 hop limit mặc định = 1", "http_put_response_hop_limit = 2", "Thử trên môi trường thật sớm"],
    ["Server không kéo được image GHCR", "Job deploy thiếu quyền packages: read", "Thêm quyền + docker login bằng GITHUB_TOKEN", "Ghi rõ quyền tối thiểu cho từng job"],
    ["Trivy báo 65 lỗ hổng HIGH/CRITICAL", "Spring Boot 3.3 và thư viện cũ", "Lên Spring Boot 3.5.16, override phiên bản, apt upgrade → còn 2", "2 lỗi CRITICAL của spring-webmvc chỉ vá ở Spring 7: ghi nhận rủi ro còn lại"],
], [3.2, 4.3, 4.5, 4.0], size=10.5)
H3("3.8.2. Chi phí vận hành")
TABLE(["Thành phần", "Cách tính", "Cách tối ưu"], [
    ["EC2 t3.small", "Theo giờ chạy", "Dừng máy khi không demo"],
    ["EBS gp3 20 GB", "GB-tháng, tính cả khi máy dừng", "Xóa khi terraform destroy"],
    ["IPv4 công khai / Elastic IP", "Tính phí theo giờ từ 02/2024", "Giải phóng khi không dùng"],
    ["Amazon S3", "GB lưu + request + dữ liệu ra Internet", "Lifecycle; presigned URL giảm lưu lượng qua EC2"],
    ["GitHub Actions, GHCR", "Trong hạn mức repo công khai", "Cache Buildx"],
], [4.0, 6.0, 6.0], size=11.5)
P("Đơn giá thay đổi theo vùng và thời điểm nên báo cáo không nêu con số; có thể tính bằng AWS Pricing Calculator với cấu hình trên. Với một máy t3.small và vài GB dữ liệu, chi phí chủ yếu "
  "đến từ EC2 và EBS, nên dừng hoặc hủy hạ tầng khi không sử dụng là biện pháp tiết kiệm hiệu quả nhất.")

# ================================================================= KET LUAN
H1("KẾT LUẬN")
H2("1. Kết quả đạt được")
TABLE(["Mục tiêu", "Kết quả"], [
    ["Ứng dụng lưu trữ file đầy đủ chức năng", "Hoàn thành F01–F08, giao diện responsive, sáng/tối, 22 REST endpoint"],
    ["Kiến trúc tương thích S3", "Chạy với SeaweedFS (local) và Amazon S3 (AWS) không đổi mã; hỗ trợ presigned URL"],
    ["Container hóa", "Dockerfile multi-stage, layered, non-root; Compose 5 service với healthcheck và profile"],
    ["CI/CD tự động", "Pipeline test → image → scan → push → deploy → smoke test; 22/22 ca kiểm thử đạt"],
    ["Hạ tầng AWS dưới dạng mã", "Terraform cho S3, IAM, EC2, SG, EIP theo nguyên tắc quyền tối thiểu; đã triển khai và kiểm thử thật"],
    ["Bảo mật, giám sát", "JWT, BCrypt, giới hạn đăng nhập, CSP, chống IDOR/XSS; Actuator, Prometheus, Grafana"],
], [5.5, 10.5], size=11.5)
P("Qua đồ án, nhóm đã vận dụng các kiến thức cốt lõi của điện toán đám mây: mô hình IaaS/PaaS/SaaS, lưu trữ đối tượng, container hóa, quản lý định danh và truy cập (IAM), "
  "hạ tầng dưới dạng mã, tự động hóa triển khai và giám sát; đồng thời rút ra bài học quý giá từ các sự cố thực tế khi chạy trên môi trường AWS.")
H2("2. Những hạn chế và thiếu sót còn tồn tại")
BUL([
    "Upload/tải trong giao diện đi qua máy chủ ứng dụng (giới hạn 100 MB/file); chưa dùng multipart upload trực tiếp lên S3.",
    "Bộ đếm chống dò mật khẩu lưu trong RAM nên chưa dùng chung khi chạy nhiều instance.",
    "PostgreSQL chạy trong container trên cùng EC2 – một điểm lỗi đơn; chưa có backup tự động.",
    "Quét Trivy ban đầu báo 65 lỗ hổng HIGH/CRITICAL; sau khi nâng phiên bản còn 2 lỗi CRITICAL ở spring-webmvc 6.2 chỉ có bản vá trên Spring 7 (Spring Boot 4). Pipeline hiện chỉ cảnh báo, chưa chặn.",
    "Bản triển khai trên AWS chỉ dùng HTTP qua địa chỉ IP vì chưa gắn tên miền, nên chưa có HTTPS.",
])
H2("3. Hướng nghiên cứu và phát triển trong tương lai")
TABLE(["Hướng", "Mô tả", "Ưu tiên"], [
    ["Upload trực tiếp lên S3", "Presigned PUT + multipart upload: file nhiều GB, giảm tải server, resume khi mất mạng", "Cao"],
    ["Thùng rác và phiên bản file", "Xóa mềm, khôi phục trong 30 ngày; tận dụng S3 versioning", "Cao"],
    ["Hạ tầng managed", "Amazon RDS (Multi-AZ, backup tự động), ECS Fargate/EKS + ALB, CloudFront", "Trung bình"],
    ["Chia sẻ nội bộ", "Chia sẻ cho user khác với quyền xem/sửa, link có mật khẩu", "Trung bình"],
    ["Bảo mật nâng cao", "Refresh token, đăng nhập Google (OAuth2), 2FA, quét virus ClamAV, rate limit bằng Redis", "Trung bình"],
    ["Vận hành", "Cảnh báo Alertmanager, log tập trung, staging environment, blue-green deploy, tên miền + HTTPS", "Thấp"],
], [4.0, 9.6, 2.4], size=11.5, center_cols=(2,), spacer=False)

# ================================================================= TAI LIEU THAM KHAO
H1("TÀI LIỆU THAM KHẢO")
REFS = [
    "P. Mell, T. Grance, “The NIST Definition of Cloud Computing,” NIST Special Publication 800-145, 2011.",
    "Amazon Web Services, “Amazon S3 User Guide,” docs.aws.amazon.com/AmazonS3.",
    "Amazon Web Services, “Authenticating Requests (AWS Signature Version 4)” và “Sharing objects with presigned URLs”.",
    "Amazon Web Services, “AWS SDK for Java 2.x Developer Guide”.",
    "VMware Tanzu, “Spring Boot Reference Documentation,” phiên bản 3.5.",
    "Spring, “Spring Security Reference” – Authentication, Headers (Content Security Policy).",
    "Docker Inc., “Dockerfile reference” và “Docker Compose specification”.",
    "GitHub, “GitHub Actions documentation” – Workflow syntax, Publishing Docker images.",
    "HashiCorp, “Terraform AWS Provider documentation”.",
    "SeaweedFS, “Amazon S3 API” – github.com/seaweedfs/seaweedfs/wiki.",
    "M. Jones, J. Bradley, N. Sakimura, “RFC 7519 – JSON Web Token (JWT),” IETF, 2015.",
    "M. Nottingham, E. Wilde, “RFC 7807 – Problem Details for HTTP APIs,” IETF, 2016.",
    "OWASP Foundation, “OWASP Top 10” và “File Upload Cheat Sheet”.",
    "A. Wiggins, “The Twelve-Factor App,” 12factor.net.",
    "Testcontainers, “Testcontainers for Java” – java.testcontainers.org; Prometheus, “Prometheus documentation” – prometheus.io/docs.",
]
for i, r in enumerate(REFS, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-1.0)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _runs(p, f"[{i}]  {r}")

# bo cac anh cua noi dung cu (khong con duoc tham chieu) de file khong phinh to
from lxml import etree
_xml = etree.tostring(doc.element, encoding="unicode")
for _rid, _rel in list(doc.part.rels.items()):
    if _rel.reltype.endswith("/image") and f'"{_rid}"' not in _xml:
        doc.part.rels.pop(_rid)

doc.core_properties.title = "Báo cáo đồ án cuối kỳ – Nimbus Drive"
doc.core_properties.subject = "Điện toán đám mây"
doc.save(OUT)
print("saved", OUT, "figures:", FIG.n)

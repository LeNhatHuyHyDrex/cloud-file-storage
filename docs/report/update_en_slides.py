"""Update the English defence deck for the Vercel + VPS deployment.

Usage: python update_en_slides.py <in.pptx> <out.pptx>
Keeps the existing design; replaces AWS content, diagrams and screenshots, adds one slide
(folder sharing, Trash, ZIP) and rewrites the speaker notes.
"""
import copy
import os
import re
import sys

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Emu

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures_en")
SCR = os.path.join(HERE, "screens_en")
SRC, DST, TMP = sys.argv[1], sys.argv[2], sys.argv[3]
VERCEL = "nimbus-drive-tan.vercel.app"

prs = Presentation(SRC)
slides = list(prs.slides)


def S(n):
    return slides[n - 1]


def shape(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


# ------------------------------------------------------------------ text helpers
def _set_para(p, text):
    runs = p.runs
    if not runs:
        p.add_run()
        runs = p.runs
    normal = next((r for r in runs if not r.font.bold), runs[0])
    bold = next((r for r in runs if r.font.bold), None)
    all_bold = bold is not None and normal._r is bold._r
    if all_bold:
        bold = None  # the whole paragraph is bold: keep that for every segment
    tpl_n = copy.deepcopy(normal._r)
    tpl_b = copy.deepcopy(bold._r) if bold is not None else None
    for r in runs:
        p._p.remove(r._r)
    end = p._p.find(qn("a:endParaRPr"))
    for i, seg in enumerate(re.split(r"\*\*", text)):
        if not seg:
            continue
        if i % 2 == 1:
            if tpl_b is not None:
                r = copy.deepcopy(tpl_b)
            else:
                r = copy.deepcopy(tpl_n)
                r.find(qn("a:rPr")).set("b", "1")
        else:
            r = copy.deepcopy(tpl_n)
            rpr = r.find(qn("a:rPr"))
        r.find(qn("a:t")).text = seg
        if end is not None:
            end.addprevious(r)
        else:
            p._p.append(r)


def set_text(slide, name, value):
    tf = shape(slide, name).text_frame
    paras = value if isinstance(value, list) else [value]
    ps = list(tf.paragraphs)
    while len(ps) < len(paras):
        new = copy.deepcopy(ps[-1]._p)
        ps[-1]._p.addnext(new)
        ps = list(tf.paragraphs)
    for p in ps[len(paras):]:
        p._p.getparent().remove(p._p)
    for p, t in zip(tf.paragraphs, paras):
        _set_para(p, t)


def link(slide, name, url):
    for r in shape(slide, name).text_frame.paragraphs[0].runs:
        r.hyperlink.address = url


def notes(slide, text, template=None):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:
        tree = ns.shapes._spTree
        for el in list(tree):
            if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
                tree.remove(el)
        for el in template.notes_slide.shapes._spTree:
            if el.tag not in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")) and not el.findall(".//" + qn("a:blip")):
                tree.append(copy.deepcopy(el))
    ns.notes_text_frame.text = text


# ------------------------------------------------------------------ image helpers
def fit_box(path, box):
    left, top, width, height = box
    w, h = Image.open(path).size
    cw = width
    ch = int(cw * h / w)
    if ch > height:
        ch = height
        cw = int(ch * w / h)
    return left + (width - cw) // 2, top + (height - ch) // 2, cw, ch


def replace_pic(slide, name, path, box=None, pad=0):
    pic = shape(slide, name)
    part, rid = slide.part.get_or_add_image_part(path)
    pic._element.blipFill.find(qn("a:blip")).set(qn("r:embed"), rid)
    if box is None:
        box = (pic.left, pic.top, pic.width, pic.height)
    box = (box[0] + pad, box[1] + pad, box[2] - 2 * pad, box[3] - 2 * pad)
    pic.left, pic.top, pic.width, pic.height = fit_box(path, box)
    for a in ("l", "t", "r", "b"):
        pass
    src = pic._element.blipFill.find(qn("a:srcRect"))
    if src is not None:
        pic._element.blipFill.remove(src)
    return pic


def box_of(slide, name):
    sh = shape(slide, name)
    return (sh.left, sh.top, sh.width, sh.height)


def delete(slide, name):
    el = shape(slide, name)._element
    el.getparent().remove(el)


def crop_to(path, aspect, out, anchor="top"):
    im = Image.open(path)
    w, h = im.size
    if w / h > aspect:
        nw = int(h * aspect)
        x0 = (w - nw) // 2
        im = im.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(w / aspect)
        y0 = 0 if anchor == "top" else (h - nh) // 2
        im = im.crop((0, y0, w, y0 + nh))
    im.save(out)
    return out


# =================================================================== slide edits
CONTENT_LABEL_OLD = "CONTAINERS, CI/CD & AWS"
for s in slides:
    for sh in s.shapes:
        if not sh.has_text_frame:
            continue
        t = sh.text_frame.text
        if t == CONTENT_LABEL_OLD:
            set_text(s, sh.name, "CONTAINERS, CI/CD & HOSTING")
        elif t.startswith("Presenter:"):
            fixed = (t.replace("Lê Nhật Huy", "Le Nhat Huy").replace("Nguyễn Văn Hùng", "Nguyen Van Hung")
                     .replace("Huỳnh Quốc Khánhy", "Le Nhat Huy").replace("Huỳnh Quốc Khánh", "Huynh Quoc Khanh"))
            if fixed != t:
                set_text(s, sh.name, fixed)

# 1 – cover
s = S(1)
set_text(s, "TextBox 10", "Da Nang, Dec 2026")
mock = crop_to(os.path.join(SCR, "03-photos.png"), 1812 / 965, os.path.join(TMP, "cover_laptop.png"))
replace_pic(s, "Picture 19", mock)
phone = crop_to(os.path.join(SCR, "16-mobile.png"), 336 / 760, os.path.join(TMP, "cover_phone.png"))
replace_pic(s, "Picture 15", phone)
live = copy.deepcopy(shape(s, "TextBox 4")._element)
shape(s, "TextBox 4")._element.getparent().append(live)
live_shape = s.shapes[-1]
live_shape.name = "LiveLink"
live_shape.left, live_shape.top, live_shape.width, live_shape.height = Emu(548640), Emu(3931920), Emu(5852160), Emu(320040)
set_text(s, "LiveLink", "LIVE  ·  " + VERCEL)
link(s, "LiveLink", "https://" + VERCEL)

# 2 – team
s = S(2)
set_text(s, "TextBox 26", "Student ID     23IT124")
set_text(s, "TextBox 28", ["Multi-stage Docker, Docker Compose", "GitHub Actions pipeline, Trivy scan",
                           "Vercel + VPS deployment, Prometheus + Grafana"])

# 3 – agenda
s = S(3)
set_text(s, "TextBox 28", "UI demo, JWT, XSS defense, 33 tests")
set_text(s, "TextBox 35", "Containers, CI/CD & hosting")
set_text(s, "TextBox 36", "Docker, GitHub Actions, Vercel + VPS, real incidents")
oval_src = shape(s, "Oval 13")._element
oval_dst = shape(s, "Oval 52")._element
for tag in ("p:spPr",):
    pass
dst_sppr = oval_dst.find(qn("p:spPr"))
src_sppr = oval_src.find(qn("p:spPr"))
for child in list(dst_sppr):
    if child.tag in (qn("a:solidFill"), qn("a:gradFill"), qn("a:ln")):
        dst_sppr.remove(child)
for child in src_sppr:
    if child.tag in (qn("a:solidFill"), qn("a:gradFill"), qn("a:ln")):
        dst_sppr.append(copy.deepcopy(child))
set_text(s, "Oval 52", "LH")
set_text(s, "TextBox 53", "Le Nhat Huy")

# 4 – goals
s = S(4)
set_text(s, "TextBox 30", "Runs on Amazon S3 or self-hosted S3 with no code change")
set_text(s, "TextBox 33", "Containers + a real deployment")
set_text(s, "TextBox 34", "Docker Compose locally; Vercel + a VPS in production")

# 5 – architecture
s = S(5)
replace_pic(s, "Picture 9", os.path.join(FIG, "architecture.png"), box_of(s, "Rounded Rectangle 8"), pad=150000)
set_text(s, "TextBox 21", "Browser downloads straight from storage")

# 6 – ports & adapters
s = S(6)
replace_pic(s, "Picture 9", os.path.join(FIG, "layers.png"), box_of(s, "Rounded Rectangle 8"), pad=160000)

# 7 – database
s = S(7)
set_text(s, "TextBox 3", "Database: 7 tables managed by Flyway")
replace_pic(s, "Picture 9", os.path.join(FIG, "erd.png"), box_of(s, "Rounded Rectangle 8"), pad=120000)
set_text(s, "TextBox 10", ["Folder tree, parent_id **ON DELETE CASCADE**", "Unique **object_key** points to storage",
                           "**192-bit** share tokens with expiry", "Folder invitations and folder links",
                           "**deleted_at** powers the 30-day Trash", "Versioned migrations V1 – V3"])

# 8 – upload flow
s = S(8)
replace_pic(s, "Picture 9", os.path.join(FIG, "sequence.png"), box_of(s, "Rounded Rectangle 8"), pad=150000)
set_text(s, "TextBox 13", "PutObject to storage first")

# 9 – features
s = S(9)
set_text(s, "TextBox 3", "Eight feature groups")
set_text(s, "TextBox 31", "Sharing")
set_text(s, "TextBox 32", "Links 1 h – 30 days, folder invitations")
set_text(s, "TextBox 41", "Trash & ZIP")
set_text(s, "TextBox 42", "30-day restore, bulk ZIP download")
set_text(s, "TextBox 47", "Search, stars, 1 GB quota, dark mode, mobile")

# 10 – sign-in / file manager
s = S(10)
replace_pic(s, "Picture 8", os.path.join(SCR, "01-login.png"))
replace_pic(s, "Picture 17", os.path.join(SCR, "02-grid.png"), (6245352, 1600200, 5394960, 3221990))

# 11 – preview / sharing
s = S(11)
delete(s, "Picture 23")
delete(s, "Picture 27")
replace_pic(s, "Picture 8", os.path.join(SCR, "04-preview.png"))
replace_pic(s, "Picture 10", os.path.join(SCR, "07-share.png"))
replace_pic(s, "Picture 13", os.path.join(SCR, "14-public.png"))
set_text(s, "TextBox 9", "Preview images, PDF, video and code in the browser")

# 12 – JWT
s = S(12)
replace_pic(s, "Picture 9", os.path.join(FIG, "auth_flow.png"), box_of(s, "Rounded Rectangle 8"), pad=140000)
replace_pic(s, "Picture 11", os.path.join(FIG, "state_login.png"), box_of(s, "Rounded Rectangle 10"), pad=90000)

# 13 – defense in depth
s = S(13)
replace_pic(s, "Picture 9", os.path.join(FIG, "defense.png"), box_of(s, "Rounded Rectangle 8"), pad=160000)
set_text(s, "TextBox 24", "Server isolation")
set_text(s, "TextBox 25", "Own user and DB role, localhost-only ports, systemd limits")

# 14 – tests
s = S(14)
set_text(s, "TextBox 3", "Test results: 33/33 passing in CI")
set_text(s, "TextBox 9", "33/33")
set_text(s, "TextBox 12", "~85%")
set_text(s, "TextBox 15", "6")
set_text(s, "TextBox 29", "UnitTests + S3ObjectStorageTest")
set_text(s, "TextBox 30", "5")
set_text(s, "TextBox 31", "File names, types, share tokens, lockout, exact-key delete")
set_text(s, "TextBox 33", "19")
set_text(s, "TextBox 34", "Isolation, quota, sharing, Trash, folder invites, ZIP, XSS")
set_text(s, "TextBox 37", "3")
set_text(s, "TextBox 38", "Flyway + JPA, folder sharing, Trash on PostgreSQL 16")

# 16 – CI/CD
s = S(16)
replace_pic(s, "Picture 9", os.path.join(FIG, "cicd.png"), box_of(s, "Rounded Rectangle 8"), pad=130000)
set_text(s, "TextBox 18", "health check, auto rollback")

# 17 – hosting
s = S(17)
set_text(s, "TextBox 3", "Hosting: Vercel for the UI, a VPS for the backend")
replace_pic(s, "Picture 9", os.path.join(FIG, "deployment.png"), box_of(s, "Rounded Rectangle 8"), pad=140000)
set_text(s, "TextBox 12", "PostgreSQL + SeaweedFS")
set_text(s, "TextBox 13", "Own database, role and bucket on the VPS")
set_text(s, "TextBox 16", "Isolated services")
set_text(s, "TextBox 17", "Own user, ports on 127.0.0.1, systemd limits")
set_text(s, "TextBox 20", "Caddy + sslip.io")
set_text(s, "TextBox 21", "HTTPS from Let's Encrypt, no domain to buy")
set_text(s, "TextBox 24", "Live on Vercel")
set_text(s, "TextBox 25", VERCEL + " – /api/* is rewritten to the VPS")

# 18 – incidents
s = S(18)
set_text(s, "TextBox 20", "Backend can't run on Vercel")
set_text(s, "TextBox 21", "Vercel serves static files, not a Java process")
set_text(s, "TextBox 22", "UI on Vercel, API on the VPS via rewrites")
set_text(s, "TextBox 24", "SeaweedFS won't start")
set_text(s, "TextBox 25", "Port 9333 already taken on the shared VPS")
set_text(s, "TextBox 26", "Ports moved to 18xxx/19xxx on 127.0.0.1")

# 19 – conclusion
s = S(19)
set_text(s, "TextBox 11", "**S3** standard + Ports & Adapters: MinIO → SeaweedFS, Amazon S3 ready, no business-code change")
set_text(s, "TextBox 15", "Testing on real systems: **33/33** passing, exposing the false-green CI")
set_text(s, "TextBox 17", "CI/CD + real hosting: one push updates the live backend; Trivy **65 → 2** CVEs")
set_text(s, "TextBox 25", "File versions")
set_text(s, "TextBox 26", "Keep and restore earlier versions of a file")
set_text(s, "TextBox 29", "Higher availability")
set_text(s, "TextBox 30", "Managed PostgreSQL with backups, a second server")
set_text(s, "TextBox 34", "Own domain, OAuth2, 2FA, Spring Boot 4")

# 20 – thank you
s = S(20)
set_text(s, "TextBox 13", VERCEL)
link(s, "TextBox 13", "https://" + VERCEL)
set_text(s, "TextBox 14", "Live web app")
set_text(s, "TextBox 25", "Team: Le Nhat Huy · Huynh Quoc Khanh · Nguyen Van Hung   |   Supervisor: Dr. Hoang Huu Duc")

# =================================================================== new slide after 11
src = S(11)
new = prs.slides.add_slide(src.slide_layout)
for ph in list(new.placeholders):
    ph._element.getparent().remove(ph._element)
for el in src.shapes._spTree.iterchildren():
    if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
        continue
    new.shapes._spTree.append(copy.deepcopy(el))
# re-point image relationships
for blip in new.shapes._spTree.iter(qn("a:blip")):
    old = blip.get(qn("r:embed"))
    part = src.part.related_part(old)
    blip.set(qn("r:embed"), new.part.relate_to(part, RT.IMAGE))
for el in new.shapes._spTree.iter():
    for attr in (qn("r:link"), qn("r:id")):
        if el.get(attr):
            el.attrib.pop(attr)
for name in ("Picture 8", "Picture 10", "Picture 13", "TextBox 9", "TextBox 12", "TextBox 14", "TextBox 15"):
    delete(new, name)
set_text(new, "TextBox 3", "Folder sharing, Trash and ZIP download")
cols = [("08-folder-share.png", "Share a folder", "Invite an account or create a folder link"),
        ("11-trash.png", "Trash", "Restore within 30 days or delete for good"),
        ("12-zip.png", "Bulk download", "Pick several items, get one ZIP")]
title_tpl = shape(new, "TextBox 11")._element
x0, y0, gap = 548640, 1554480, 182880
w = (11091672 - 2 * gap) // 3
h = int(w * 1290 / 2160)
for i, (img, title, desc) in enumerate(cols):
    x = x0 + i * (w + gap)
    pic = new.shapes.add_picture(os.path.join(SCR, img), Emu(x), Emu(y0), Emu(w), Emu(h))
    ln = pic._element.spPr.makeelement(qn("a:ln"), {"w": "9525"})
    sf = etree.SubElement(ln, qn("a:solidFill"))
    etree.SubElement(sf, qn("a:srgbClr"), val="D5DEEA")
    pic._element.spPr.append(ln)
    t = copy.deepcopy(title_tpl)
    new.shapes._spTree.append(t)
    sh = new.shapes[-1]
    sh.name = f"ColTitle {i}"
    sh.left, sh.top, sh.width, sh.height = Emu(x), Emu(y0 + h + 120000), Emu(w), Emu(365760)
    set_text(new, sh.name, title)
    d = copy.deepcopy(title_tpl)
    new.shapes._spTree.append(d)
    sh = new.shapes[-1]
    sh.name = f"ColDesc {i}"
    sh.left, sh.top, sh.width, sh.height = Emu(x), Emu(y0 + h + 470000), Emu(w), Emu(500000)
    set_text(new, sh.name, desc)
    for r in sh.text_frame.paragraphs[0].runs:
        r.font.bold = False
        r.font.size = shape(src, "TextBox 12").text_frame.paragraphs[0].runs[0].font.size
        col = shape(src, "TextBox 12").text_frame.paragraphs[0].runs[0].font.color
        if col and col.type is not None:
            r.font.color.rgb = col.rgb
delete(new, "TextBox 11")
set_text(new, "TextBox 19", "Deleted items keep their place for 30 days; the stored object is removed only after the purge")
# move the new slide to position 12
lst = prs.slides._sldIdLst
ids = list(lst)
lst.remove(ids[-1])
lst.insert(11, ids[-1])
slides = list(prs.slides)

# renumber page labels
for i, s in enumerate(slides, 1):
    for sh in s.shapes:
        if sh.has_text_frame and re.fullmatch(r"\d\d", sh.text_frame.text.strip()) and sh.left > 10000000 and sh.top > 6000000:
            set_text(s, sh.name, "%02d" % i)

# =================================================================== speaker notes
N = {}
N[1] = ("Good morning, everyone, and thank you for being here. Our project is Nimbus Drive, a cloud file storage app. "
        "You can think of it as a small Google Drive that we built ourselves. The backend is Spring Boot, the files live in "
        "S3-compatible object storage, and every change goes through an automated CI/CD pipeline. It's online right now: the "
        "web interface runs on Vercel, and the API and the database run on our own VPS. The address is on the slide. "
        "My name is Huy, and I'll start.")
N[2] = ("There are three of us. I'm Huy, the team lead. I worked on the backend and the overall architecture. Hung built the web "
        "interface and wrote most of the tests. Khanh took care of the infrastructure: Docker, the pipeline, and the deployment "
        "on Vercel and the VPS. Each of us will present the part we built.")
N[3] = ("We've split the talk into five parts. I'll do the overview and the design. Then Hung shows the product, security and "
        "testing. After that, Khanh explains containers, CI/CD and where the system runs. I'll come back at the end for the "
        "conclusion, and then we'll do a short demo on the live site.")
N[4] = ("So, what problem are we solving? People keep more and more files online, and almost every cloud drive is built on "
        "S3-style object storage. At the same time, deploying by hand is slow and breaks easily, and tying yourself to one "
        "provider is risky. That gave us four goals. One, a complete web app, not just an API. Two, an S3-compatible design, so "
        "we can change the storage provider without touching the code. Three, containers for development and a real deployment "
        "on the Internet. And four, an automated path from a commit all the way to production.")
N[5] = ("This is the overall architecture. The key idea is that information about a file and the file itself live in two "
        "different places. Users, folders, file metadata and share links go into PostgreSQL. The actual bytes go into object "
        "storage, under a flat key made of the owner and a random ID. Because of that, folders are only virtual. Renaming or "
        "moving a folder is just a database update; nothing is copied in storage. For downloads, the server hands the browser a "
        "presigned URL, so the file comes straight from storage instead of going through our app.")
N[6] = ("To stay independent from the provider, the storage layer sits behind one small interface with four methods: put, get, "
        "delete and presign. The S3 implementation uses the AWS SDK, but it works with any S3-compatible service: Amazon S3, "
        "SeaweedFS, Ceph or MinIO. Which one we use is just an environment variable. This wasn't only theory. In the middle of "
        "the project, MinIO stopped publishing community builds, and we moved to SeaweedFS by changing configuration. Not one "
        "line of business code changed.")
N[7] = ("Here's the database. We have seven tables now. The four main ones are users, folders, files and share links. Folders "
        "point to their parent, so they form a tree, and deleting a folder cascades down. Each file has a unique object key that "
        "points to storage. The newer tables handle folder invitations, folder links, and a small retry queue for objects we "
        "failed to delete. Files and folders also have a deleted_at column, and that's how the Trash works. Every schema change "
        "is a Flyway migration, so the database always matches the code.")
N[8] = ("This slide is about order, and it's probably our most important design decision. We have two systems, storage and the "
        "database, and no distributed transaction between them. So on upload, we first check the token and the quota. Then we "
        "write the file to storage. Only after that do we save the metadata. If the database step fails, we delete the object "
        "straight away. On delete, we go the other way: commit the database first, then remove the object. The result is that "
        "the database never points to a file that doesn't exist. The worst case is a leftover object, and that's much better "
        "than losing someone's file. Now Hung will show you the product.")
N[9] = ("Thanks, Huy. Hi, I'm Hung. I'll start with what the app can do. We group the features into eight areas. Accounts use "
        "JWT and BCrypt, and an account is locked for a few minutes after five wrong passwords. You can drag and drop many files "
        "at once, up to 100 megabytes each, with a progress bar. Folders can be nested. You can preview images, PDFs, videos, "
        "audio and code in the browser. For sharing, there are links that last from one hour to thirty days, and you can also "
        "invite another account into a folder. Downloads use a presigned URL that's valid for fifteen minutes. Deleted files go "
        "to the Trash for thirty days, and you can download several items as one ZIP. On top of that, there's search, stars, a "
        "1 GB quota, dark mode and a mobile layout.")
N[10] = ("These screenshots come from the live system. On the left is the sign-in page. Wrong input gives a clear message, and "
         "after five failed attempts the account is locked. On the right is the main page: folders, a thumbnail grid, and a "
         "storage bar that shows your usage by file type. One choice I'd like to point out: the whole interface is plain "
         "JavaScript, with no framework and no build step. We did that on purpose. It lets us keep a strict content security "
         "policy that only allows scripts from our own site.")
N[11] = ("Next, preview and sharing. On the left, an image opens right in the browser; PDFs, videos and code work the same way. "
         "In the middle is the share dialog. You pick how long the link lasts, copy it, and you can revoke it whenever you want. "
         "On the right is what a guest sees. They can download the file without an account. There's one security detail here. "
         "If someone uploads an HTML or SVG file, we never display it inside the page. We always force a download, and that "
         "blocks stored XSS.")
N[12] = ("These three features came in the last part of the project. On the left, you can share a whole folder. Either you "
         "invite another account, and they have to accept, or you create a link for the folder. Access is read-only, and the "
         "owner can take it back at any time. In the middle is the Trash. When you delete something, it stays here for thirty "
         "days. You can restore it or delete it for good, and an hourly job cleans up anything older. On the right, you select "
         "several files and download them as one ZIP. The server streams the archive, so even a big folder doesn't fill up the "
         "memory.")
N[13] = ("Now, how sign-in works. When you log in, the server returns a signed JWT that's valid for 24 hours. On every request, "
         "a filter checks the signature and the expiry, then passes the username into the services as the owner, and every "
         "query is filtered by that owner. If you ask for another user's file, you get 404, not 403, so you can't even tell that "
         "the file exists. There's no session on the server, which makes it easy to run more instances. Passwords are hashed "
         "with BCrypt. After five failed logins, the account is locked for five minutes with HTTP 429. One trade-off we "
         "accepted: a JWT can't really be cancelled before it expires.")
N[14] = ("We don't rely on a single protection. Think of it as four rings. The first is authentication and authorization: JWT, "
         "BCrypt, and queries that always filter by owner. The second is XSS, handled in two ways: a strict content security "
         "policy, and forced downloads with a sandbox for HTML and SVG. The third is input control. We clean file names and block "
         "path traversal. The fourth is the server itself. Nimbus Drive has its own system user and its own database role, its "
         "ports only listen on localhost, and systemd limits its memory and CPU. So if one ring fails, the others still protect "
         "the data.")
N[15] = ("Last, testing. We have 33 automated tests, all passing on GitHub Actions, none skipped, with about 85 percent line "
         "coverage. Three tests cover the JWT service. Five unit tests cover file names, file types, share tokens, the login "
         "lockout, and deleting exactly the right storage key. The biggest group is nineteen API tests with MockMvc. They go "
         "through real HTTP flows: user isolation, quota, sharing, the Trash, folder invitations, ZIP downloads and XSS. The last "
         "six run against real systems in Docker: three on PostgreSQL 16 and three on SeaweedFS. For me, those six are the most "
         "useful ones, and Khanh will tell you why. Over to you, Khanh.")
N[16] = ("Thanks, Hung. I'm Khanh, and I'll talk about how we build and run the system. We start with Docker. The Dockerfile has "
         "two stages. The first one has the JDK and Maven; it builds the app and splits the jar into layers. The second one only "
         "has the JRE, so the final image is small, and when only our code changes, a rebuild takes seconds. The container runs "
         "as a non-root user and has a health check. With Docker Compose, one command starts the app, PostgreSQL and SeaweedFS, "
         "plus Caddy and monitoring when we need them. We use Compose for development and for the integration tests. Production "
         "is a bit different, and I'll explain why in a moment.")
N[17] = ("This is our pipeline on GitHub Actions. There are three jobs. The test job runs on every push and pull request, "
         "including the integration tests. The image job builds the Docker image, scans it with Trivy and pushes it to GitHub's "
         "registry, tagged with latest and the commit hash. On the main branch, the deploy job builds the jar and publishes it "
         "as a release. Our server checks that release every minute, installs the new jar and restarts the app. If the health "
         "check doesn't pass within ninety seconds, it puts the old version back on its own. The job only turns green when the "
         "live site reports the commit we just pushed. And because the server pulls, GitHub never holds a key to it. The web "
         "pages on Vercel rarely change, and we publish them with one Vercel command.")
N[18] = ("So where does the system actually run? We used to run it on AWS, but keeping it online for weeks costs money, so we "
         "moved. The web interface is just static files, so it's on Vercel, which is free for a project like ours. Vercel can't "
         "run a Java process, so the API, PostgreSQL and SeaweedFS run on a VPS we already rent. Vercel forwards every /api "
         "request to the VPS, so the browser only talks to one address. That means no CORS, and the token never goes to another "
         "domain. The VPS also runs other projects, so we kept Nimbus Drive apart: its own user, its own folder, its own "
         "database role, ports only on localhost, and memory limits in systemd. We didn't install Docker there, because it "
         "rewrites firewall rules the other services depend on. For HTTPS without buying a domain, we use sslip.io names, and "
         "Caddy gets real Let's Encrypt certificates for them.")
N[19] = ("Things didn't always go smoothly, so here are six real problems and what we learned from them. First, MinIO stopped "
         "its community builds, and we switched to SeaweedFS through configuration. Second, a false green CI: an old "
         "Testcontainers version silently skipped four tests, so the pipeline was green without really testing. We upgraded it, "
         "and now the pipeline fails if anything is skipped. Third, we found out the backend can't run on Vercel at all, so we "
         "split the system: the interface on Vercel, the API on the VPS. Fourth, SeaweedFS wouldn't start on the VPS, because "
         "port 9333 was already taken by another program. We moved all its ports and bound them to localhost. Fifth, Trivy found "
         "65 vulnerabilities. After upgrading Spring Boot and a few libraries, two are left, and those need Spring 7. And last, "
         "the interface looked inconsistent, so we built a small design system. Huy will wrap up.")
N[20] = ("Thanks, Khanh. To sum up, we're taking away four lessons. One: if you follow the S3 standard and keep a clean "
         "interface, changing the storage provider is just configuration. Two: a careful write order between storage and the "
         "database is enough; we didn't need distributed transactions. Three: testing against real systems finds bugs that mocks "
         "hide, like the false green CI. Four: with CI/CD, one push to main tests everything and updates the live backend by "
         "itself. We also know our limits. Uploads still go through the server and stop at 100 megabytes, and "
         "everything runs on one VPS without automatic backups. So next we'd like direct uploads to storage, file versions, "
         "managed PostgreSQL with backups, and stronger security with our own domain, OAuth2 and two-factor login.")
N[21] = ("That's the end of our presentation. Thank you for listening. We'll now show a quick demo on the live site, "
         "nimbus-drive-tan.vercel.app. Anyone can also run the whole system locally with one docker compose command, the API is "
         "documented in Swagger, and the tests run with Maven verify. We're happy to take your questions.")
assert len(slides) == 21
for i, s in enumerate(slides, 1):
    notes(s, N[i], template=slides[10])

# =================================================================== video + mobile slide (after sharing/trash/zip)
src = slides[11]
mob = prs.slides.add_slide(src.slide_layout)
for ph in list(mob.placeholders):
    ph._element.getparent().remove(ph._element)
for el in src.shapes._spTree.iterchildren():
    if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
        continue
    off = el.find(".//" + qn("a:off"))
    if el.tag == qn("p:pic") and off is not None and off.get("y") == "1554480":
        continue
    mob.shapes._spTree.append(copy.deepcopy(el))
for blip in mob.shapes._spTree.iter(qn("a:blip")):
    old = blip.get(qn("r:embed"))
    blip.set(qn("r:embed"), mob.part.relate_to(src.part.related_part(old), RT.IMAGE))
for el in mob.shapes._spTree.iter():
    for attr in (qn("r:link"), qn("r:id")):
        if el.get(attr):
            el.attrib.pop(attr)
title_tpl = copy.deepcopy(shape(mob, "ColTitle 0")._element)
desc_tpl = copy.deepcopy(shape(mob, "ColDesc 0")._element)
for i in range(3):
    delete(mob, f"ColTitle {i}")
    delete(mob, f"ColDesc {i}")
set_text(mob, "TextBox 3", "Video preview and the phone layout")
for sh in list(mob.shapes):
    if sh.top is not None and 5200000 < sh.top < 6200000 and sh.width > 200000 and not sh.name.startswith("Presenter"):
        sh._element.getparent().remove(sh._element)
x, y0, h = 640080, 1554480, 3931920
for i, (img, w, title, desc) in enumerate([
        ("17-video.png", int(3931920 * 2160 / 1290), "Video in the browser", "Plays in the page, nothing to save first"),
        ("16-mobile.png", int(3931920 * 780 / 1688), "On a phone", "Same files, touch layout"),
        ("16-mobile-preview.png", int(3931920 * 780 / 1688), "Preview", "Open a photo with one tap")]):
    pic = mob.shapes.add_picture(os.path.join(SCR, img), Emu(x), Emu(y0), Emu(w), Emu(h))
    ln = pic._element.spPr.makeelement(qn("a:ln"), {"w": "9525"})
    etree.SubElement(etree.SubElement(ln, qn("a:solidFill")), qn("a:srgbClr"), val="D5DEEA")
    pic._element.spPr.append(ln)
    for tpl, name, text, top, height in ((title_tpl, f"MobTitle {i}", title, y0 + h + 90000, 320000),
                                         (desc_tpl, f"MobDesc {i}", desc, y0 + h + 400000, 420000)):
        mob.shapes._spTree.append(copy.deepcopy(tpl))
        sh = mob.shapes[-1]
        sh.name = name
        sh.left, sh.top, sh.width, sh.height = Emu(x), Emu(top), Emu(w), Emu(height)
        set_text(mob, name, text)
    x += w + 228600
lst = prs.slides._sldIdLst
ids = list(lst)
lst.remove(ids[-1])
lst.insert(12, ids[-1])
slides = list(prs.slides)
for i, s in enumerate(slides, 1):
    for sh in s.shapes:
        if sh.has_text_frame and re.fullmatch(r"\d\d", sh.text_frame.text.strip()) and sh.left > 10000000 and sh.top > 6000000:
            set_text(s, sh.name, "%02d" % i)
notes(slides[12], (
    "Two more things. On the left, a video we uploaded is playing inside the browser. The page fetches it with your login "
    "and plays it right there, so you don't have to save it to your computer first. Preview works for files up to 50 "
    "megabytes; anything bigger, you just download. On the right is the same site on a phone. We didn't build a separate "
    "mobile app. The layout changes with the screen size, so you can browse your folders and open a photo with one tap. "
    "These are real photos in a real account on the live site. Next, I'll show you how sign-in works."), template=slides[10])

# check for AWS-deployment wording left on slides
for i, s in enumerate(slides, 1):
    for sh in s.shapes:
        if sh.has_text_frame:
            t = sh.text_frame.text
            for bad in ("AWS", "EC2", "Terraform", "IAM", "Sydney", "khanhhuynh", "22/22", "Studen "):
                if bad in t:
                    print("LEFTOVER slide", i, sh.name, "|", t[:90])
prs.save(DST)
print("saved", DST)

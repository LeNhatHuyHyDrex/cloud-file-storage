"""Sinh them cac so do UML (lop, hoat dong, trang thai) cho bao cao do an."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle

OUT = os.path.join(os.path.dirname(__file__), "figures")
os.makedirs(OUT, exist_ok=True)
plt.rcParams["font.family"] = "Segoe UI"

INK = "#13222b"
MUTED = "#5b6b75"
C = {"client": "#e6eef2", "app": "#dfe9ee", "db": "#e3ebf3", "s3": "#f4ecdf", "ops": "#e2efe8", "edge": "#f0e8da", "gray": "#eef1f3", "bad": "#f6e3e0"}
B = {"client": "#16384a", "app": "#16384a", "db": "#3a6a96", "s3": "#a07a42", "ops": "#3f8263", "edge": "#8f6c3e", "gray": "#8c9ba4", "bad": "#b3362f"}


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def arrow(ax, a, b, label="", color=INK, style="-|>", ls="-", off=(0, 0.08), rad=0.0, fs=8.5, lw=1.4):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=13, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], label, ha="center", va="bottom",
                fontsize=fs, color=color, bbox=dict(fc="white", ec="none", pad=1.0))


# ---------------------------------------------------------------- 1. Class diagram
def cls(ax, x, ytop, w, name, lines, kind, stereo=None, fs=8.2):
    lh = 0.235
    hh = 0.42 if not stereo else 0.62
    h = hh + lh * len(lines) + 0.12
    y = ytop - h
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.06", fc="white", ec=B[kind], lw=1.5))
    ax.add_patch(FancyBboxPatch((x, ytop - hh), w, hh, boxstyle="round,pad=0.0,rounding_size=0.06", fc=C[kind], ec=B[kind], lw=1.5))
    if stereo:
        ax.text(x + w / 2, ytop - 0.17, stereo, ha="center", va="center", fontsize=7.5, color=MUTED, style="italic")
        ax.text(x + w / 2, ytop - 0.43, name, ha="center", va="center", fontsize=9.5, weight="bold", color=INK)
    else:
        ax.text(x + w / 2, ytop - hh / 2, name, ha="center", va="center", fontsize=9.5, weight="bold", color=INK)
    for i, ln in enumerate(lines):
        ax.text(x + 0.12, ytop - hh - 0.08 - lh * (i + 0.5), ln, va="center", fontsize=fs, color=INK)
    return (x, y, w, h)


fig, ax = canvas(13, 9.6)
ent = {}
ent["user"] = cls(ax, 0.2, 9.4, 2.7, "AppUser", ["id : Long", "username : String", "passwordHash : String", "quotaBytes : long", "createdAt : Instant"], "client")
ent["folder"] = cls(ax, 3.3, 9.4, 2.7, "Folder", ["id : UUID", "name : String", "parentId : UUID", "owner : String", "createdAt : Instant"], "edge")
ent["file"] = cls(ax, 6.4, 9.4, 3.1, "FileMeta", ["id : UUID", "objectKey : String", "originalName : String", "contentType : String", "size : long", "owner : String", "folderId : UUID", "starred : boolean", "uploadedAt : Instant"], "s3")
ent["share"] = cls(ax, 9.9, 9.4, 2.9, "ShareLink", ["id : UUID", "token : String", "fileId : UUID", "owner : String", "expiresAt : Instant", "downloadCount : int", "isExpired() : boolean"], "ops")
svc = {}
svc["login"] = cls(ax, 0.2, 5.55, 2.7, "LoginAttemptService", ["isLocked(user) : boolean", "failed(user)", "succeeded(user)"], "gray")
svc["folder"] = cls(ax, 3.3, 5.55, 2.7, "FolderService", ["create(owner, name, parent)", "rename(owner, id, name)", "path(owner, id)", "delete(owner, id)"], "app")
svc["file"] = cls(ax, 6.4, 5.55, 3.1, "FileService", ["upload(file, owner, folder)", "list / search / recent", "presign(meta) : URL", "rename / move / star", "deleteAll(metas)", "findOwned(id, owner)"], "app")
svc["share"] = cls(ax, 9.9, 5.55, 2.9, "ShareService", ["create(owner, fileId, hours)", "resolve(token) : ShareLink", "revoke(owner, id)", "countDownload(link)"], "app")
sto = {}
sto["port"] = cls(ax, 6.4, 2.75, 3.1, "ObjectStorage", ["put(key, in, size, type)", "get(key) : InputStream", "delete(key)", "presignDownload(...) : URL"], "s3", stereo="«interface»")
sto["s3"] = cls(ax, 3.3, 1.55, 2.7, "S3ObjectStorage", ["AWS SDK v2 · S3Client", "S3Presigner · ensureBucket()"], "s3")
sto["local"] = cls(ax, 9.9, 1.55, 2.9, "LocalObjectStorage", ["lưu trên thư mục ổ đĩa", "dùng cho dev / kiểm thử"], "gray")

# quan he thuc the
arrow(ax, (2.9, 8.7), (3.3, 8.7), "1..*", style="-", off=(0, 0.05), fs=8)
arrow(ax, (6.0, 8.5), (6.4, 8.5), "1..*", style="-", off=(0, 0.05), fs=8)
arrow(ax, (9.5, 8.5), (9.9, 8.5), "1..*", style="-", off=(0, 0.05), fs=8)
# service -> thuc the (quan ly)
for k, e in (("login", "user"), ("folder", "folder"), ("file", "file"), ("share", "share")):
    xe = ent[e][0] + ent[e][2] / 2
    arrow(ax, (svc[k][0] + svc[k][2] / 2, svc[k][1] + svc[k][3]), (xe, ent[e][1]), "", style="-|>", ls="--", color=MUTED)
ax.text(1.6, 7.0, "quản lý", ha="center", fontsize=8, color=MUTED, bbox=dict(fc="white", ec="none", pad=1))
# service <-> service
arrow(ax, (6.0, 4.9), (6.4, 4.9), "", color=B["db"])
ax.text(6.2, 5.0, "gọi", ha="center", fontsize=7.5, color=B["db"])
arrow(ax, (9.9, 4.9), (9.5, 4.9), "", color=B["db"])
ax.text(9.7, 5.0, "gọi", ha="center", fontsize=7.5, color=B["db"])
# FileService -> ObjectStorage
fs_bottom = svc["file"][1]
arrow(ax, (7.95, fs_bottom), (7.95, sto["port"][1] + sto["port"][3]), "dùng", color=B["s3"], off=(0.3, 0.0))
# realization
arrow(ax, (4.65, sto["s3"][1] + sto["s3"][3]), (6.4, sto["port"][1] + 0.5), "", style="-|>", ls="--", color=B["s3"], rad=0.0)
arrow(ax, (11.35, sto["local"][1] + sto["local"][3]), (9.5, sto["port"][1] + 0.5), "", style="-|>", ls="--", color=B["s3"], rad=0.0)
ax.text(5.1, 2.95, "implements", fontsize=7.5, color=B["s3"], rotation=18)
ax.text(10.3, 2.95, "implements", fontsize=7.5, color=B["s3"], rotation=-18)
save(fig, "class_diagram.png")


# ---------------------------------------------------------------- 2. Activity helpers
def start(ax, x, y):
    ax.add_patch(Circle((x, y), 0.14, fc=INK, ec=INK))


def end(ax, x, y):
    ax.add_patch(Circle((x, y), 0.17, fc="white", ec=INK, lw=1.6))
    ax.add_patch(Circle((x, y), 0.10, fc=INK, ec=INK))


def action(ax, x, y, text, w=3.6, h=0.5, kind="app", fs=9):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.0,rounding_size=0.2", fc=C[kind], ec=B[kind], lw=1.5))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK)


def decision(ax, x, y, text, w=3.0, h=0.78, fs=8.6):
    ax.add_patch(Polygon([(x - w / 2, y), (x, y + h / 2), (x + w / 2, y), (x, y - h / 2)], closed=True, fc="#fff8e8", ec=B["edge"], lw=1.5))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK)


def err(ax, x, y, text, w=2.5, h=0.5):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.0,rounding_size=0.2", fc=C["bad"], ec=B["bad"], lw=1.5))
    ax.text(x, y, text, ha="center", va="center", fontsize=8.4, color=B["bad"])


# ---------------------------------------------------------------- 3. Activity: upload
fig, ax = canvas(9, 12.6)
cx, ex = 3.0, 7.0
y = 12.3
start(ax, cx, y)
steps = [("Chọn hoặc kéo-thả file trên giao diện", "action"),
         ("Gửi POST /api/files (multipart + Bearer JWT)", "action"),
         ("JWT hợp lệ?", "dec", "401 Unauthorized"),
         ("File không rỗng, thư mục đích thuộc owner?", "dec", "400 / 404"),
         ("Đã dùng + dung lượng file ≤ quota?", "dec", "413 Payload Too Large"),
         ("Làm sạch tên file, suy ra MIME", "action"),
         ("PutObject lên S3  key = owner/uuid", "action"),
         ("Ghi S3 thành công?", "dec", "502 Bad Gateway"),
         ("INSERT metadata vào PostgreSQL", "action"),
         ("Ghi DB thành công?", "dec", "Xóa object vừa ghi → 500"),
         ("Tăng metric nimbus.files.uploaded", "action"),
         ("Trả 201 Created, hiển thị file trong danh sách", "action")]
prev = y - 0.14
y -= 0.75
for s_ in steps:
    if s_[1] == "action":
        action(ax, cx, y, s_[0], w=4.6)
        arrow(ax, (cx, prev), (cx, y + 0.25), "")
        prev = y - 0.25
        y -= 0.85
    else:
        decision(ax, cx, y, s_[0], w=4.6, h=0.8)
        arrow(ax, (cx, prev), (cx, y + 0.4), "")
        err(ax, ex, y, s_[2], w=2.9)
        arrow(ax, (cx + 2.3, y), (ex - 1.45, y), "Không", color=B["bad"], off=(0, 0.03))
        prev = y - 0.4
        ax.text(cx + 0.1, y - 0.5, "Có", fontsize=8, color=B["ops"])
        y -= 0.95
end(ax, cx, y + 0.1)
arrow(ax, (cx, prev), (cx, y + 0.27), "")
save(fig, "activity_upload.png")

# ---------------------------------------------------------------- 4. Activity: tai qua link chia se
fig, ax = canvas(9, 11.2)
y = 10.9
start(ax, cx, y)
steps = [("Khách mở /share.html?t=<token>", "action"),
         ("Gọi GET /api/public/shares/{token}", "action"),
         ("Token tồn tại?", "dec", "404 Link không tồn tại"),
         ("Link còn hạn (expires_at)?", "dec", "410 Link đã hết hạn"),
         ("File gốc còn tồn tại?", "dec", "404 File đã bị xóa"),
         ("Hiển thị tên, kích thước, loại file", "action"),
         ("Khách bấm Tải xuống", "action"),
         ("GET /api/public/shares/{token}/download", "action"),
         ("Stream từ storage, CSP sandbox, HTML bị ép tải về", "action"),
         ("download_count + 1", "action")]
prev = y - 0.14
y -= 0.75
for s_ in steps:
    if s_[1] == "action":
        action(ax, cx, y, s_[0], w=4.8)
        arrow(ax, (cx, prev), (cx, y + 0.25), "")
        prev = y - 0.25
        y -= 0.85
    else:
        decision(ax, cx, y, s_[0], w=4.2, h=0.8)
        arrow(ax, (cx, prev), (cx, y + 0.4), "")
        err(ax, ex, y, s_[2], w=2.9)
        arrow(ax, (cx + 2.1, y), (ex - 1.45, y), "Không", color=B["bad"], off=(0, 0.03))
        prev = y - 0.4
        ax.text(cx + 0.1, y - 0.5, "Có", fontsize=8, color=B["ops"])
        y -= 0.95
end(ax, cx, y + 0.1)
arrow(ax, (cx, prev), (cx, y + 0.27), "")
save(fig, "activity_share.png")

# ---------------------------------------------------------------- 5. State: khoa dang nhap
fig, ax = canvas(11, 5.2)


def state(x, y, w, h, title, sub, kind):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.25", fc=C[kind], ec=B[kind], lw=1.8))
    ax.text(x + w / 2, y + h / 2 + 0.17, title, ha="center", va="center", fontsize=10.5, weight="bold", color=INK)
    ax.text(x + w / 2, y + h / 2 - 0.2, sub, ha="center", va="center", fontsize=8.5, color=MUTED)


ax.add_patch(Circle((0.5, 2.6), 0.14, fc=INK, ec=INK))
state(1.1, 1.9, 2.3, 1.4, "Bình thường", "failures = 0", "ops")
state(4.5, 1.9, 2.6, 1.4, "Đang đếm lỗi", "failures = 1 … 4", "edge")
state(8.2, 1.9, 2.6, 1.4, "Bị khóa", "5 phút · HTTP 429", "bad")
arrow(ax, (0.64, 2.6), (1.1, 2.6))
arrow(ax, (3.4, 3.0), (4.5, 3.0), "sai mật khẩu", off=(0, 0.04))
arrow(ax, (4.5, 2.2), (3.4, 2.2), "đăng nhập đúng", off=(0, -0.38), color=B["ops"])
arrow(ax, (7.1, 3.0), (8.2, 3.0), "sai lần 5", off=(0, 0.04), color=B["bad"])
arrow(ax, (8.2, 2.2), (7.1, 2.2), "hết 5 phút,\nsai lại", off=(0, -0.62), color=B["edge"])
arrow(ax, (9.5, 1.9), (2.25, 1.9), "", color=B["ops"], rad=-0.28)
ax.text(5.8, 0.55, "hết 5 phút + đăng nhập đúng", ha="center", fontsize=8.5, color=B["ops"])
arrow(ax, (5.1, 3.3), (6.5, 3.3), "", color=B["edge"], rad=-1.3)
ax.text(5.8, 4.32, "sai tiếp (< 5 lần)", ha="center", fontsize=8.5, color=B["edge"])
ax.text(9.5, 3.55, "Trong thời gian khóa, mật khẩu đúng\nvẫn bị từ chối (429)", ha="center", fontsize=8, color=B["bad"])
save(fig, "state_login.png")
print("ok2")

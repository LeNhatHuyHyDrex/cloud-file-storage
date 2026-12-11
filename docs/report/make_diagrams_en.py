"""English diagrams for the report and slides (Vercel + VPS deployment).

Run:  python make_diagrams_en.py   ->  figures_en/*.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle, Ellipse

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures_en")
os.makedirs(OUT, exist_ok=True)
plt.rcParams["font.family"] = "Segoe UI"

INK = "#13222b"
MUTED = "#5b6b75"
C = {"client": "#e6eef2", "app": "#dfe9ee", "db": "#e3ebf3", "s3": "#f4ecdf", "ops": "#e2efe8", "edge": "#f0e8da",
     "gray": "#eef1f3", "bad": "#f6e3e0", "vercel": "#ececec"}
B = {"client": "#16384a", "app": "#16384a", "db": "#3a6a96", "s3": "#a07a42", "ops": "#3f8263", "edge": "#8f6c3e",
     "gray": "#8c9ba4", "bad": "#b3362f", "vercel": "#111111"}

VERCEL_URL = "nimbus-drive-tan.vercel.app"
API_HOST = "nimbus.103-130-219-114.sslip.io"


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def box(ax, x, y, w, h, title, sub="", kind="app", fs=11):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=C[kind], ec=B[kind], lw=1.8))
    ax.text(x + w / 2, y + h / 2 + (0.15 if sub else 0), title, ha="center", va="center", fontsize=fs, weight="bold", color=INK)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.2, sub, ha="center", va="center", fontsize=fs - 2.6, color=MUTED, linespacing=1.25)


def arrow(ax, a, b, label="", color=INK, style="-|>", ls="-", off=(0, 0.1), rad=0.0, fs=8.5, lw=1.5):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=14, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], label, ha="center", va="bottom",
                fontsize=fs, color=color, bbox=dict(fc="white", ec="none", pad=1.2))


def zone(ax, x, y, w, h, label, fc="#fafafa", ec="#cbd5e1", ls="--", color=MUTED):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.2", fc=fc, ec=ec, lw=1.3, ls=ls))
    ax.text(x + 0.2, y + h - 0.32, label, fontsize=9.5, color=color, weight="bold")


# ------------------------------------------------------------------ 1. Overall architecture
fig, ax = canvas(13, 6.6)
zone(ax, 2.55, 3.85, 2.6, 2.45, "Vercel (edge network)", fc="#f6f6f6", ec="#9ca3af")
zone(ax, 5.55, 0.3, 7.25, 6.0, "VPS (Ubuntu 24.04)  ·  systemd services", fc="#fafafa")
box(ax, 0.15, 2.7, 2.0, 1.2, "Browser", "HTML/CSS/JS SPA", "client")
box(ax, 2.75, 4.05, 2.2, 1.55, "Web UI", "static files + CDN\nrewrite /api/* → VPS", "vercel", 10.5)
box(ax, 5.8, 2.7, 1.7, 1.2, "Caddy", "HTTPS · Let's Encrypt", "edge", 10.5)
box(ax, 8.0, 2.45, 2.3, 1.7, "Spring Boot API", "Java 21 · nimbus-app\n127.0.0.1:18091", "app", 11)
box(ax, 10.7, 4.5, 1.95, 1.15, "PostgreSQL 16", "database: nimbus", "db", 10)
box(ax, 10.7, 2.7, 1.95, 1.2, "SeaweedFS", "S3 API · nimbus-s3\n127.0.0.1:18333", "s3", 10)
box(ax, 10.7, 0.6, 1.95, 1.05, "Actuator", "health · metrics", "ops", 10)
arrow(ax, (2.15, 3.6), (2.75, 4.5), "HTTPS", off=(-0.25, 0.0))
arrow(ax, (4.95, 4.6), (6.55, 3.9), "HTTPS (proxy /api)", off=(0.35, 0.18), rad=-0.15)
arrow(ax, (7.5, 3.3), (8.0, 3.3))
arrow(ax, (10.3, 3.9), (10.7, 4.85), "JDBC", off=(-0.15, 0.05))
arrow(ax, (10.3, 3.3), (10.7, 3.3), "SigV4", off=(0, 0.05))
arrow(ax, (9.9, 2.45), (10.7, 1.4), "", color=B["ops"])
arrow(ax, (1.15, 2.7), (6.6, 2.7), "presigned URL → Caddy → SeaweedFS (direct download, 15 min)",
      color=B["s3"], ls="--", rad=0.32, off=(0.0, -1.55))
ax.text(8.0, 2.1, "controller → service → repository / ObjectStorage", ha="left", fontsize=8.2, color=MUTED)
save(fig, "architecture.png")

# ------------------------------------------------------------------ 2. Layers + port/adapter
fig, ax = canvas(11, 5.2)
layers = [("REST Controllers", "Auth · Me · File · Folder · Share · Trash · Archive  |  JWT filter · CSP · RFC 7807", "client"),
          ("Services (business logic)", "FileService · FolderService · ShareService · TrashService · LoginAttemptService", "app"),
          ("Persistence", "Spring Data JPA repositories  →  PostgreSQL / H2", "db")]
for i, (t, s, k) in enumerate(layers):
    box(ax, 0.3, 3.8 - i * 1.5, 6.4, 1.1, t, s, k)
for i in range(2):
    arrow(ax, (3.5, 3.8 - i * 1.5), (3.5, 3.4 - i * 1.5))
box(ax, 7.4, 2.3, 3.2, 1.1, "«port» ObjectStorage", "put · get · delete · presign", "edge")
box(ax, 7.4, 0.3, 1.5, 1.2, "S3Object\nStorage", "", "s3", 10)
box(ax, 9.1, 0.3, 1.5, 1.2, "LocalObject\nStorage", "", "gray", 10)
arrow(ax, (6.7, 2.85), (7.4, 2.85))
arrow(ax, (8.15, 1.5), (8.6, 2.3), ls="--")
arrow(ax, (9.85, 1.5), (9.4, 2.3), ls="--")
ax.text(9.0, 3.65, "app.storage.type = s3 | local", ha="center", fontsize=9, color=MUTED)
save(fig, "layers.png")

# ------------------------------------------------------------------ 3. ERD
fig, ax = canvas(13, 7.4)
ax.set_ylim(-0.3, 7.4)


def table(x, y, name, cols, kind, w=3.0):
    h = 0.4 * (len(cols) + 1)
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.01,rounding_size=0.08", fc="white", ec=B[kind], lw=1.6))
    ax.add_patch(FancyBboxPatch((x, y - 0.4), w, 0.4, boxstyle="round,pad=0.01,rounding_size=0.08", fc=C[kind], ec=B[kind], lw=1.6))
    ax.text(x + w / 2, y - 0.2, name, ha="center", va="center", weight="bold", fontsize=10.5, color=INK)
    for i, c in enumerate(cols):
        ax.text(x + 0.13, y - 0.4 * (i + 1.5), c, va="center", fontsize=8.4, color=INK if ("PK" in c or "FK" in c) else MUTED,
                weight="bold" if "PK" in c else "normal")
    return h


table(0.2, 7.1, "users", ["PK id BIGINT", "username VARCHAR(50) UNIQUE", "password_hash (BCrypt)", "quota_bytes BIGINT", "created_at"], "client")
table(4.6, 7.1, "folders", ["PK id UUID", "name VARCHAR(255)", "FK parent_id → folders (CASCADE)", "owner → users.username",
                            "deleted_at, trash_batch", "created_at"], "edge", w=3.3)
table(4.6, 3.9, "files", ["PK id UUID", "object_key UNIQUE (owner/uuid)", "original_name, content_type", "size BIGINT, starred",
                          "FK folder_id → folders", "deleted_at, trash_batch", "owner, uploaded_at"], "s3", w=3.3)
table(9.4, 3.9, "share_links", ["PK id UUID", "token VARCHAR(64) UNIQUE", "FK file_id → files (CASCADE)", "expires_at (NULL = never)",
                                "download_count INT"], "ops", w=3.3)
table(9.4, 7.1, "folder_invitations", ["PK id UUID", "FK folder_id → folders", "owner, recipient", "status (PENDING/ACCEPTED/…)",
                                       "UNIQUE (folder_id, recipient)"], "db", w=3.3)
table(0.2, 3.9, "folder_links", ["PK id UUID", "FK folder_id → folders", "token VARCHAR(64) UNIQUE", "expires_at"], "gray")
table(0.2, 1.4, "pending_object_deletions", ["PK object_key", "created_at"], "bad")
arrow(ax, (3.2, 6.1), (4.6, 6.1), "1 — n", off=(0, 0.02))
arrow(ax, (6.25, 4.3), (6.25, 3.9), "1 — n", off=(0.42, -0.12))
arrow(ax, (7.9, 2.3), (9.4, 2.3), "1 — n", off=(0, 0.02))
arrow(ax, (7.9, 6.3), (9.4, 6.3), "1 — n", off=(0, 0.02))
arrow(ax, (4.6, 5.0), (3.2, 3.3), "1 — n", off=(0.1, 0.05))
ax.text(1.7, -0.15, "Objects whose S3 delete failed are retried later", ha="center", fontsize=8, color=MUTED)
save(fig, "erd.png")

# ------------------------------------------------------------------ 4. CI/CD
fig, ax = canvas(13.5, 5.6)
ax.text(0.2, 5.2, "GitHub Actions  ·  .github/workflows/ci-cd.yml   +   Vercel", fontsize=11, weight="bold", color=INK)
box(ax, 0.2, 2.3, 1.85, 1.4, "git push / PR", "GitHub", "gray", 10.5)
box(ax, 2.5, 2.3, 2.0, 1.4, "Build & Test", "mvn verify · JUnit 5\nTestcontainers · JaCoCo", "client", 10.5)
box(ax, 5.0, 3.55, 2.0, 1.25, "Docker image", "multi-stage · layered", "app", 10.5)
box(ax, 7.4, 3.55, 2.0, 1.25, "Trivy scan", "CVE HIGH/CRITICAL", "edge", 10.5)
box(ax, 9.8, 3.55, 2.0, 1.25, "Push GHCR", "latest · sha-<commit>", "s3", 10.5)
box(ax, 5.0, 1.2, 2.0, 1.25, "Package jar", "Spring Boot fat jar", "app", 10.5)
box(ax, 7.4, 1.2, 2.4, 1.25, "Deploy to VPS", "SCP jar → systemctl\nrestart nimbus-app", "ops", 10.5)
box(ax, 10.2, 1.2, 2.0, 1.25, "Smoke test", "/actuator/health = UP\nelse roll back", "ops", 10.5)
box(ax, 2.5, 0.05, 2.0, 0.85, "Vercel", "redeploys the web UI", "vercel", 9.5)
arrow(ax, (2.05, 3.0), (2.5, 3.0))
arrow(ax, (4.5, 3.25), (5.0, 4.1))
arrow(ax, (4.5, 2.75), (5.0, 1.9))
arrow(ax, (7.0, 4.17), (7.4, 4.17))
arrow(ax, (9.4, 4.17), (9.8, 4.17))
arrow(ax, (7.0, 1.82), (7.4, 1.82))
arrow(ax, (9.8, 1.82), (10.2, 1.82))
arrow(ax, (1.1, 2.3), (2.5, 0.5), "", color=B["vercel"], ls="--")
ax.text(5.0, 5.0, "every push & PR builds the image; only main pushes it", fontsize=8.3, color=MUTED)
ax.text(7.4, 0.75, "main branch + DEPLOY_ENABLED = true", fontsize=8.3, color=MUTED)
ax.text(4.7, 0.3, "vercel deploy --prod (static UI + rewrites)", fontsize=8.3, color=MUTED)
save(fig, "cicd.png")

# ------------------------------------------------------------------ 5. Deployment on Vercel + VPS
fig, ax = canvas(13, 7.0)
zone(ax, 0.2, 4.15, 3.6, 2.55, "Vercel  ·  " + VERCEL_URL, fc="#f6f6f6", ec="#6b7280", ls="-", color="#111111")
box(ax, 0.45, 4.4, 3.1, 1.6, "Static web UI", "index · app · share pages\nCSP headers · /api rewrite", "vercel", 10.5)
zone(ax, 4.4, 0.25, 8.4, 6.45, "VPS  ·  Ubuntu 24.04  ·  4 vCPU / 4 GB  ·  ufw + fail2ban", fc="#f8f5ef", ec="#a07a42", ls="-", color="#8f6c3e")
box(ax, 4.7, 4.55, 2.2, 1.25, "Caddy", "TLS for " + "nimbus.*.sslip.io\nnimbus-s3.*.sslip.io", "edge", 10)
ax.add_patch(FancyBboxPatch((7.3, 1.85), 5.2, 4.25, boxstyle="round,pad=0.02,rounding_size=0.15", fc="white", ec="#94a3b8", lw=1.2, ls="--"))
ax.text(7.45, 5.8, "user nimbus · /opt/nimbus · only 127.0.0.1", fontsize=8.6, color=MUTED)
box(ax, 7.55, 3.95, 2.3, 1.45, "nimbus-app", "Spring Boot jar\nMemoryMax 768 MB", "app", 10.5)
box(ax, 10.05, 3.95, 2.25, 1.45, "nimbus-s3", "SeaweedFS (S3 API)\nMemoryMax 400 MB", "s3", 10.5)
box(ax, 7.55, 2.1, 4.75, 1.3, "PostgreSQL 16 (shared cluster)", "own database 'nimbus' + own role, no rights on other databases", "db", 10)
box(ax, 4.7, 0.55, 3.3, 1.0, "Other services on the VPS", "separate ports, users and sites", "gray", 9.5)
box(ax, 0.45, 1.35, 3.1, 1.15, "GitHub Actions", "SSH deploy (jar)", "client", 10)
box(ax, 0.45, 2.9, 3.1, 0.9, "Browser", "", "client", 10)
arrow(ax, (2.0, 3.8), (2.0, 4.4), "", color=INK)
arrow(ax, (3.55, 5.2), (4.7, 5.2), "/api/*", off=(0, 0.05))
arrow(ax, (3.55, 3.35), (4.7, 4.75), "presigned GET", color=B["s3"], ls="--", off=(-0.25, 0.1))
arrow(ax, (6.9, 5.1), (7.55, 4.75), "")
arrow(ax, (6.9, 4.75), (10.05, 4.15), "", color=B["s3"], ls="--", rad=0.25)
arrow(ax, (9.85, 4.65), (10.05, 4.65))
arrow(ax, (8.7, 3.95), (8.7, 3.4))
arrow(ax, (3.55, 1.9), (7.55, 4.1), "", color=B["client"], rad=-0.15)
ax.text(5.3, 2.35, "scp + systemctl restart", fontsize=8.3, color=B["client"])
save(fig, "deployment.png")

# ------------------------------------------------------------------ 6. Sequence: upload + presigned
fig, ax = canvas(12, 6.4)
actors = [("Browser", 1.0, "client"), ("Spring Boot", 4.2, "app"), ("PostgreSQL", 7.4, "db"), ("S3 storage", 10.6, "s3")]
for n, x, k in actors:
    box(ax, x - 0.9, 5.6, 1.8, 0.6, n, "", k, 10)
    ax.plot([x, x], [0.4, 5.6], color="#cbd5e1", lw=1.2, ls="--")
msgs = [(1.0, 4.2, "POST /api/files (multipart, Bearer JWT)", B["client"]),
        (4.2, 4.2, "verify JWT · check folder ownership · quota", MUTED),
        (4.2, 10.6, "PutObject  key = owner/uuid", B["s3"]), (4.2, 7.4, "INSERT files (metadata)", B["db"]),
        (4.2, 1.0, "201 Created  {id, name, size, ...}", B["app"]), (1.0, 4.2, "GET /api/files/{id}/presign", B["client"]),
        (4.2, 1.0, "SigV4-signed URL, expires in 15 minutes", B["app"]), (1.0, 10.6, "GET object directly (bypasses the app)", B["s3"])]
y = 5.1
for a, b, t, col in msgs:
    if a == b:
        ax.text(a + 0.15, y, "» " + t, fontsize=8.6, color=col, va="center")
    else:
        arrow(ax, (a, y), (b, y), t, color=col, off=(0, 0.03))
    y -= 0.6
ax.text(6.0, 0.05, "If the DB write fails, the uploaded object is deleted (no orphans). Deleting a file: commit the DB first, delete the object afterwards.",
        ha="center", fontsize=8.4, color=INK)
save(fig, "sequence.png")

# ------------------------------------------------------------------ 7. Use case
fig, ax = canvas(11.5, 6.4)
ax.add_patch(FancyBboxPatch((2.6, 0.2), 6.3, 6.0, boxstyle="round,pad=0.02,rounding_size=0.2", fc="#fafafa", ec="#94a3b8", lw=1.2))
ax.text(5.75, 5.9, "Nimbus Drive", ha="center", fontsize=11, weight="bold")


def actor(x, y, name):
    ax.add_patch(plt.Circle((x, y + 0.55), 0.18, fc="white", ec=INK, lw=1.4))
    ax.plot([x, x], [y + 0.37, y - 0.1], color=INK, lw=1.4)
    ax.plot([x - 0.3, x + 0.3], [y + 0.2, y + 0.2], color=INK, lw=1.4)
    ax.plot([x, x - 0.25], [y - 0.1, y - 0.45], color=INK, lw=1.4)
    ax.plot([x, x + 0.25], [y - 0.1, y - 0.45], color=INK, lw=1.4)
    ax.text(x, y - 0.75, name, ha="center", fontsize=9.5, weight="bold")


actor(1.2, 3.3, "User")
actor(10.4, 4.0, "Guest (with link)")
actor(10.4, 1.2, "DevOps")
ucs = ["Register / log in", "Upload / download / preview files", "Manage folders, rename, move", "Search, star, recent",
       "Share files and folders by link", "Invite another user to a folder", "Trash: restore or delete forever",
       "Download several items as ZIP"]
for i, u in enumerate(ucs):
    yy = 5.35 - i * 0.62
    ax.add_patch(Ellipse((4.7, yy), 3.5, 0.5, fc=C["client"], ec=B["client"], lw=1.2))
    ax.text(4.7, yy, u, ha="center", va="center", fontsize=8.6)
    ax.plot([1.5, 2.95], [3.5, yy], color="#94a3b8", lw=0.9)
ax.add_patch(Ellipse((7.8, 4.0), 1.9, 0.52, fc=C["s3"], ec=B["s3"], lw=1.2))
ax.text(7.8, 4.0, "Open a share link", ha="center", va="center", fontsize=8.6)
ax.plot([8.75, 10.1], [4.0, 4.2], color="#94a3b8", lw=0.9)
ax.add_patch(Ellipse((7.8, 1.0), 1.9, 0.52, fc=C["ops"], ec=B["ops"], lw=1.2))
ax.text(7.8, 1.0, "Deploy · monitor", ha="center", va="center", fontsize=8.6)
ax.plot([8.75, 10.1], [1.0, 1.4], color="#94a3b8", lw=0.9)
save(fig, "usecase.png")

# ------------------------------------------------------------------ 8. JWT authentication
fig, ax = canvas(12, 4.6)
actors = [("Browser", 1.2, "client"), ("API · Security + JWT", 4.6, "app"), ("Controller / Service", 8.0, "db"), ("PostgreSQL", 10.9, "gray")]
for n, x, k in actors:
    box(ax, x - 1.0, 3.8, 2.0, 0.55, n, "", k, 9.5)
    ax.plot([x, x], [0.35, 3.8], color="#cbd5e1", lw=1.2, ls="--")
rows = [(1.2, 4.6, "POST /api/auth/login {username, password}", B["client"]),
        (4.6, 10.9, "find user · BCrypt.matches · LoginAttemptService", B["db"]),
        (4.6, 1.2, "200 {HS256 token, valid 24 h}", B["app"]),
        (1.2, 4.6, "GET /api/files  Authorization: Bearer <token>", B["client"]),
        (4.6, 8.0, "verify signature + expiry → principal = username", B["app"]),
        (8.0, 10.9, "every query filters owner = username", B["db"])]
y = 3.35
for a, b, t, col in rows:
    arrow(ax, (a, y), (b, y), t, color=col, off=(0, 0.03))
    y -= 0.52
ax.text(6.0, 0.05, "Stateless: no server-side session, so it scales out easily; a wrong or expired token gets 401.", ha="center", fontsize=8.8, color=INK)
save(fig, "auth_flow.png")

# ------------------------------------------------------------------ 9. Share link lifecycle
fig, ax = canvas(11, 3.8)
box(ax, 0.2, 1.7, 1.9, 1.1, "Created", "192-bit token", "client", 10)
box(ax, 3.2, 1.7, 2.2, 1.1, "Active", "anyone with the link", "ops", 10)
box(ax, 6.6, 2.5, 2.3, 0.95, "Expired", "HTTP 410 Gone", "edge", 10)
box(ax, 6.6, 0.8, 2.3, 0.95, "Revoked", "HTTP 404", "gray", 10)
box(ax, 3.2, 0.0, 2.2, 0.8, "File deleted", "links removed (CASCADE)", "s3", 9)
arrow(ax, (2.1, 2.25), (3.2, 2.25), "POST /shares", off=(0, 0.05))
arrow(ax, (5.4, 2.5), (6.6, 2.9), "after expires_at", off=(-0.2, 0.15))
arrow(ax, (5.4, 1.95), (6.6, 1.3), "DELETE /shares/{id}", off=(-0.15, -0.5))
arrow(ax, (4.3, 0.8), (4.3, 1.7))
ax.text(4.4, 3.05, "each download: download_count + 1", ha="center", fontsize=8.5, color=B["ops"])
ax.text(5.5, -0.35, "The public page returns only the name, size and type; no object key or account details.", ha="center", fontsize=8.5, color=INK)
save(fig, "share_state.png")

# ------------------------------------------------------------------ 10. Defense in depth
fig, ax = canvas(11, 5.4)
bands = [("1. Hosts and network (Vercel + VPS)", "ufw opens only 22/80/443 · fail2ban · services bind to 127.0.0.1 · dedicated user + systemd limits", "s3"),
         ("2. Edge (Vercel, Caddy)", "HTTPS everywhere · CSP headers · 110 MB body limit · /actuator/prometheus blocked", "edge"),
         ("3. Application (Spring)", "CSP · stateless JWT · login rate limit · DTO validation · RFC 7807", "app"),
         ("4. Data", "queries scoped to owner · 404 instead of 403 · BCrypt · 192-bit share tokens · own DB role", "db")]
for i, (t, sub, k) in enumerate(bands):
    box(ax, 0.3, 4.1 - i * 1.3, 10.2, 1.0, t, sub, k, 11)
    if i:
        arrow(ax, (5.4, 4.1 - (i - 1) * 1.3), (5.4, 4.1 - i * 1.3 + 1.0))
ax.text(5.4, 0.0, "An attacker has to get through all four layers; one weak layer does not expose the whole system.", ha="center", fontsize=9, color=INK)
save(fig, "defense.png")


# ------------------------------------------------------------------ 11. Class diagram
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
ent, svc, sto = {}, {}, {}
ent["user"] = cls(ax, 0.2, 9.4, 2.7, "AppUser", ["id : Long", "username : String", "passwordHash : String", "quotaBytes : long", "createdAt : Instant"], "client")
ent["folder"] = cls(ax, 3.3, 9.4, 2.7, "Folder", ["id : UUID", "name : String", "parentId : UUID", "owner : String", "deletedAt : Instant"], "edge")
ent["file"] = cls(ax, 6.4, 9.4, 3.1, "FileMeta", ["id : UUID", "objectKey : String", "originalName : String", "contentType : String", "size : long", "owner : String", "folderId : UUID", "starred : boolean", "deletedAt : Instant"], "s3")
ent["share"] = cls(ax, 9.9, 9.4, 2.9, "ShareLink", ["id : UUID", "token : String", "fileId : UUID", "owner : String", "expiresAt : Instant", "downloadCount : int", "isExpired() : boolean"], "ops")
svc["login"] = cls(ax, 0.2, 5.55, 2.7, "LoginAttemptService", ["isLocked(user) : boolean", "failed(user)", "succeeded(user)"], "gray")
svc["folder"] = cls(ax, 3.3, 5.55, 2.7, "FolderService", ["create(owner, name, parent)", "rename(owner, id, name)", "path(owner, id)", "delete → trash"], "app")
svc["file"] = cls(ax, 6.4, 5.55, 3.1, "FileService", ["upload(file, owner, folder)", "list / search / recent", "presign(meta) : URL", "rename / move / star", "moveToTrash(metas)", "findOwned(id, owner)"], "app")
svc["share"] = cls(ax, 9.9, 5.55, 2.9, "ShareService", ["create(owner, fileId, hours)", "resolve(token) : ShareLink", "revoke(owner, id)", "countDownload(link)"], "app")
sto["port"] = cls(ax, 6.4, 2.75, 3.1, "ObjectStorage", ["put(key, in, size, type)", "get(key) : InputStream", "delete(key)", "presignDownload(...) : URL"], "s3", stereo="«interface»")
sto["s3"] = cls(ax, 3.3, 1.55, 2.7, "S3ObjectStorage", ["AWS SDK v2 · S3Client", "S3Presigner · ensureBucket()"], "s3")
sto["local"] = cls(ax, 9.9, 1.55, 2.9, "LocalObjectStorage", ["stores objects on local disk", "used for dev / testing"], "gray")
arrow(ax, (2.9, 8.7), (3.3, 8.7), "1..*", style="-", off=(0, 0.05), fs=8)
arrow(ax, (6.0, 8.5), (6.4, 8.5), "1..*", style="-", off=(0, 0.05), fs=8)
arrow(ax, (9.5, 8.5), (9.9, 8.5), "1..*", style="-", off=(0, 0.05), fs=8)
for k, e in (("login", "user"), ("folder", "folder"), ("file", "file"), ("share", "share")):
    xe = ent[e][0] + ent[e][2] / 2
    arrow(ax, (svc[k][0] + svc[k][2] / 2, svc[k][1] + svc[k][3]), (xe, ent[e][1]), "", ls="--", color=MUTED)
ax.text(1.6, 7.0, "manages", ha="center", fontsize=8, color=MUTED, bbox=dict(fc="white", ec="none", pad=1))
arrow(ax, (6.0, 4.9), (6.4, 4.9), "", color=B["db"])
ax.text(6.2, 5.0, "calls", ha="center", fontsize=7.5, color=B["db"])
arrow(ax, (9.9, 4.9), (9.5, 4.9), "", color=B["db"])
ax.text(9.7, 5.0, "calls", ha="center", fontsize=7.5, color=B["db"])
arrow(ax, (7.95, svc["file"][1]), (7.95, sto["port"][1] + sto["port"][3]), "uses", color=B["s3"], off=(0.3, 0.0))
arrow(ax, (4.65, sto["s3"][1] + sto["s3"][3]), (6.4, sto["port"][1] + 0.5), "", ls="--", color=B["s3"])
arrow(ax, (11.35, sto["local"][1] + sto["local"][3]), (9.5, sto["port"][1] + 0.5), "", ls="--", color=B["s3"])
ax.text(5.1, 2.95, "implements", fontsize=7.5, color=B["s3"], rotation=18)
ax.text(10.3, 2.95, "implements", fontsize=7.5, color=B["s3"], rotation=-18)
save(fig, "class_diagram.png")


# ------------------------------------------------------------------ 12/13. Activities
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


def activity(name, steps, height, dec_w):
    fig, ax = canvas(9, height)
    cx, ex = 3.0, 7.0
    y = height - 0.3
    start(ax, cx, y)
    prev = y - 0.14
    y -= 0.75
    for s_ in steps:
        if s_[1] == "action":
            action(ax, cx, y, s_[0], w=4.8)
            arrow(ax, (cx, prev), (cx, y + 0.25))
            prev = y - 0.25
            y -= 0.85
        else:
            decision(ax, cx, y, s_[0], w=dec_w, h=0.8)
            arrow(ax, (cx, prev), (cx, y + 0.4))
            err(ax, ex, y, s_[2], w=2.9)
            arrow(ax, (cx + dec_w / 2, y), (ex - 1.45, y), "No", color=B["bad"], off=(0, 0.03))
            prev = y - 0.4
            ax.text(cx + 0.1, y - 0.5, "Yes", fontsize=8, color=B["ops"])
            y -= 0.95
    end(ax, cx, y + 0.1)
    arrow(ax, (cx, prev), (cx, y + 0.27))
    save(fig, name)


activity("activity_upload.png", [
    ("Pick or drag and drop files in the UI", "action"),
    ("Send POST /api/files (multipart + Bearer JWT)", "action"),
    ("Is the JWT valid?", "dec", "401 Unauthorized"),
    ("File not empty, folder owned by user?", "dec", "400 / 404"),
    ("Used + file size ≤ quota?", "dec", "413 Payload Too Large"),
    ("Clean the file name, infer the MIME type", "action"),
    ("PutObject to S3  key = owner/uuid", "action"),
    ("S3 write succeeded?", "dec", "502 Bad Gateway"),
    ("INSERT metadata into PostgreSQL", "action"),
    ("DB write succeeded?", "dec", "Delete the object → 500"),
    ("Increment metric nimbus.files.uploaded", "action"),
    ("Return 201 Created, show the file in the list", "action")], 12.6, 4.6)

activity("activity_share.png", [
    ("Guest opens /share.html?t=<token>", "action"),
    ("Call GET /api/public/shares/{token}", "action"),
    ("Does the token exist?", "dec", "404 Link not found"),
    ("Still valid (expires_at)?", "dec", "410 Link expired"),
    ("Does the file still exist?", "dec", "404 File deleted"),
    ("Show name, size and file type", "action"),
    ("Guest clicks Download", "action"),
    ("GET /api/public/shares/{token}/download", "action"),
    ("Stream from storage, CSP sandbox, HTML forced to download", "action"),
    ("download_count + 1", "action")], 11.2, 4.2)

# ------------------------------------------------------------------ 14. Login lockout state
fig, ax = canvas(11, 5.2)


def state(x, y, w, h, title, sub, kind):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.25", fc=C[kind], ec=B[kind], lw=1.8))
    ax.text(x + w / 2, y + h / 2 + 0.17, title, ha="center", va="center", fontsize=10.5, weight="bold", color=INK)
    ax.text(x + w / 2, y + h / 2 - 0.2, sub, ha="center", va="center", fontsize=8.5, color=MUTED)


ax.add_patch(Circle((0.5, 2.6), 0.14, fc=INK, ec=INK))
state(1.1, 1.9, 2.3, 1.4, "Normal", "failures = 0", "ops")
state(4.5, 1.9, 2.6, 1.4, "Counting failures", "failures = 1 … 4", "edge")
state(8.2, 1.9, 2.6, 1.4, "Locked", "5 minutes · HTTP 429", "bad")
arrow(ax, (0.64, 2.6), (1.1, 2.6))
arrow(ax, (3.4, 3.0), (4.5, 3.0), "wrong password", off=(0, 0.04))
arrow(ax, (4.5, 2.2), (3.4, 2.2), "correct login", off=(0, -0.38), color=B["ops"])
arrow(ax, (7.1, 3.0), (8.2, 3.0), "5th failure", off=(0, 0.04), color=B["bad"])
arrow(ax, (8.2, 2.2), (7.1, 2.2), "after 5 min,\nwrong again", off=(0, -0.62), color=B["edge"])
arrow(ax, (9.5, 1.9), (2.25, 1.9), "", color=B["ops"], rad=-0.28)
ax.text(5.8, 0.55, "after 5 minutes + correct login", ha="center", fontsize=8.5, color=B["ops"])
arrow(ax, (5.1, 3.3), (6.5, 3.3), "", color=B["edge"], rad=-1.3)
ax.text(5.8, 4.32, "another failure (< 5)", ha="center", fontsize=8.5, color=B["edge"])
ax.text(9.5, 3.55, "While locked, even the correct\npassword is rejected (429)", ha="center", fontsize=8, color=B["bad"])
save(fig, "state_login.png")
print("ok", sorted(os.listdir(OUT)))

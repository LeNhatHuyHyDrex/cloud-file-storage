"""Update the English report for the Vercel + VPS deployment.

Usage: python update_en_report.py <input.docx> <output.docx>
Edits the existing document in place (keeps its styles, cover, numbering), then
`finalize_docx.ps1` refreshes the TOC / list of figures / list of tables in Word.
"""
import copy
import os
import re
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Emu
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures_en")
SCR = os.path.join(HERE, "screens_en")
SRC, DST = sys.argv[1], sys.argv[2]

VERCEL = "https://nimbus-drive-tan.vercel.app"
API = "nimbus.103-130-219-114.sslip.io"
S3PUB = "nimbus-s3.103-130-219-114.sslip.io"

doc = Document(SRC)
body = doc.element.body
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# ----------------------------------------------------------------- helpers
def text_of(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def style_of(p):
    return p.xpath("string(./w:pPr/w:pStyle/@w:val)")


def body_paras():
    return [p for p in body.iter(qn("w:p")) if not style_of(p).lower().startswith(("toc", "tableoffigures"))]


def find_p(prefix, style=None, contains=False):
    hits = []
    for p in body_paras():
        t = text_of(p).strip()
        if (prefix in t) if contains else t.startswith(prefix):
            if style is None or style_of(p).lower().startswith(style.lower()):
                hits.append(p)
    if not hits:
        raise KeyError("paragraph not found: " + prefix)
    return hits[0]


def base_rpr(p):
    for r in p.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if r.find(qn("w:t")) is not None:
            if rpr is None:
                return None
            rpr = copy.deepcopy(rpr)
            for tag in ("w:b", "w:bCs", "w:i", "w:iCs", "w:noProof"):
                for e in rpr.findall(qn(tag)):
                    rpr.remove(e)
            return rpr
    return None


def make_run(text, rpr, bold=False, italic=False):
    r = doc.element.makeelement(qn("w:r"), {})
    rp = copy.deepcopy(rpr) if rpr is not None else doc.element.makeelement(qn("w:rPr"), {})
    if bold:
        rp.insert(0, doc.element.makeelement(qn("w:b"), {}))
    if italic:
        rp.insert(0, doc.element.makeelement(qn("w:i"), {}))
    if len(rp):
        r.append(rp)
    t = doc.element.makeelement(qn("w:t"), {})
    t.text = text
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    r.append(t)
    return r


def set_text(p, text, rpr="keep"):
    """Replace the runs of p with text; **bold** segments are bold."""
    rp = base_rpr(p) if rpr == "keep" else rpr
    for child in list(p):
        if child.tag in (qn("w:r"), qn("w:hyperlink"), qn("w:proofErr")):
            p.remove(child)
    for i, seg in enumerate(re.split(r"\*\*", text)):
        if seg:
            p.append(make_run(seg, rp, bold=(i % 2 == 1)))
    return p


def replace_in_p(prefix, old, new, **kw):
    p = find_p(prefix, **kw)
    t = text_of(p)
    if old not in t:
        raise KeyError(f"'{old}' not in paragraph '{prefix}'")
    set_text(p, t.replace(old, new))
    return p


def clone_after(ref, text, template=None):
    tpl = template if template is not None else ref
    p = copy.deepcopy(tpl)
    for b in p.findall(qn("w:bookmarkStart")) + p.findall(qn("w:bookmarkEnd")):
        p.remove(b)
    set_text(p, text, rpr=base_rpr(tpl))
    ref.addnext(p)
    return p


def tables():
    return list(body.iter(qn("w:tbl")))


def find_table(*header_cells):
    for t in tables():
        first = t.find(qn("w:tr"))
        cells = [text_of(c).strip() for c in first.findall(qn("w:tc"))]
        if all(h in cells for h in header_cells):
            return t
    raise KeyError("table not found: " + str(header_cells))


def set_cell(tc, text):
    ps = tc.findall(qn("w:p"))
    for extra in ps[1:]:
        tc.remove(extra)
    set_text(ps[0], text)


def set_rows(tbl, rows, header=None):
    trs = tbl.findall(qn("w:tr"))
    head, data = trs[0], trs[1:]
    if header:
        for tc, v in zip(head.findall(qn("w:tc")), header):
            set_cell(tc, v)
    tpl = data[0]
    for tr in data:
        tbl.remove(tr)
    for row in rows:
        tr = copy.deepcopy(tpl)
        tcs = tr.findall(qn("w:tc"))
        assert len(tcs) == len(row), (len(tcs), row)
        for tc, v in zip(tcs, row):
            set_cell(tc, v)
        tbl.append(tr)


def rows_of(tbl):
    return [[text_of(c).strip() for c in tr.findall(qn("w:tc"))] for tr in tbl.findall(qn("w:tr"))[1:]]


def set_code(tbl, lines):
    tc = tbl.find(".//" + qn("w:tc"))
    ps = tc.findall(qn("w:p"))
    tpl = ps[0]
    for p in ps:
        tc.remove(p)
    for line in lines:
        p = copy.deepcopy(tpl)
        set_text(p, line)
        tc.append(p)


def code_replace(tbl, mapping):
    for t in tbl.iter(qn("w:t")):
        for a, b in mapping:
            if t.text and a in t.text:
                t.text = t.text.replace(a, b)


# ----------------------------------------------------------------- images
def fit(path, cx_max, cy_max):
    w, h = Image.open(path).size
    cx = cx_max
    cy = int(cx * h / w)
    if cy > cy_max:
        cy = cy_max
        cx = int(cy * w / h)
    return cx, cy


def set_extent(pic_p, cx, cy):
    for e in pic_p.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent"):
        e.set("cx", str(cx)); e.set("cy", str(cy))
    for e in pic_p.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}ext"):
        e.set("cx", str(cx)); e.set("cy", str(cy))


def pic_paras():
    out = []
    for p in body.iter(qn("w:p")):
        blips = list(p.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"))
        if blips:
            out.append((p, blips[0].get(qn("r:embed"))))
    return out


MAX_W = 5580000          # 15.5 cm, as used by the original figures
MAX_H = 7200000          # 20 cm


def replace_image(pic_p, rid, path, max_h=MAX_H, max_w=MAX_W):
    part = doc.part.related_parts[rid]
    new_rid, _ = doc.part.get_or_add_image(path)
    for b in pic_p.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
        b.set(qn("r:embed"), new_rid)
    cx, cy = fit(path, max_w, max_h)
    set_extent(pic_p, cx, cy)


_docpr = [9000]


def add_figure_after(ref_caption, pic_template, cap_template, path, caption, max_h=MAX_H):
    pic = copy.deepcopy(pic_template)
    rid, _ = doc.part.get_or_add_image(path)
    for b in pic.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
        b.set(qn("r:embed"), rid)
    for d in pic.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr"):
        _docpr[0] += 1
        d.set("id", str(_docpr[0])); d.set("name", "Picture %d" % _docpr[0])
    set_extent(pic, *fit(path, MAX_W, max_h))
    ref_caption.addnext(pic)
    cap = copy.deepcopy(cap_template)
    for b in cap.findall(qn("w:bookmarkStart")) + cap.findall(qn("w:bookmarkEnd")):
        cap.remove(b)
    runs = [r for r in cap.findall(qn("w:r")) if r.find(qn("w:t")) is not None]
    runs[-1].find(qn("w:t")).text = ". " + caption
    pic.addnext(cap)
    return cap


def caption_p(pic_p):
    nxt = pic_p.getnext()
    assert style_of(nxt) == "Caption", text_of(nxt)
    return nxt


def set_caption(cap, caption):
    runs = [r for r in cap.findall(qn("w:r")) if r.find(qn("w:t")) is not None]
    runs[-1].find(qn("w:t")).text = ". " + caption


# =================================================================== CONTENT
# ---- cover / front matter
for p in body_paras():
    if text_of(p).strip() == "Da Nang, November 2026":
        for t in p.iter(qn("w:t")):
            t.text = t.text.replace("November", "December")

replace_in_p("First of all, we would like", "so that the product is not merely a simulation but actually runs on AWS.",
             "so that the product is not merely a simulation but actually runs on the Internet.")

abbr = find_table("No.", "Term", "Abbreviation")
terms = [("Amazon Web Services", "AWS"), ("Application Programming Interface", "API"), ("Content Delivery Network", "CDN"),
         ("Content Security Policy", "CSP"), ("Continuous Integration / Continuous Delivery", "CI/CD"),
         ("Cross-Origin Resource Sharing", "CORS"), ("Cross-Site Scripting", "XSS"), ("Data Transfer Object", "DTO"),
         ("Domain Name System", "DNS"), ("Elastic Block Store", "EBS"), ("GitHub Container Registry", "GHCR"),
         ("Infrastructure as a Service", "IaaS"), ("Insecure Direct Object Reference", "IDOR"),
         ("Jakarta Persistence API", "JPA"), ("JSON Web Token", "JWT"), ("Platform as a Service", "PaaS"),
         ("Representational State Transfer", "REST"), ("Secure Shell", "SSH"), ("Simple Storage Service", "S3"),
         ("Software as a Service", "SaaS"), ("Transport Layer Security", "TLS"), ("Universally Unique Identifier", "UUID"),
         ("User Interface", "UI"), ("Virtual Private Server", "VPS")]
set_rows(abbr, [[str(i + 1), a, b] for i, (a, b) in enumerate(terms)])

# ---- introduction
p = find_p("Package the application with", style="ListBullet")
set_text(p, "Package the application with **Docker / Docker Compose** and deploy it for real at low cost: the web interface on "
            "**Vercel**, the API, the PostgreSQL database and the object storage on a **VPS**.")
replace_in_p("The subjects of the study", "need their own storage (self-hosted) or a deployment on AWS",
             "need their own storage (self-hosted) on a low-cost server")
replace_in_p("The subjects of the study", "container packaging, AWS infrastructure and the CI/CD pipeline",
             "container packaging, deployment on Vercel and a VPS, and the CI/CD pipeline")
p = find_p("The project applies the method of studying official documentation")
set_text(p, "The project applies the method of studying official documentation (Amazon S3 User Guide, Spring Boot Reference, Docker, "
            "GitHub Actions, Vercel, Caddy, systemd), requirements analysis and UML modeling (use case, ERD, class, activity, sequence, "
            "state), iterative development with automated testing (unit, API with MockMvc, integration with Testcontainers), and "
            "deployment to a real Internet-facing environment to uncover errors that only appear outside the developer's machine.")
replace_in_p("The report consists of only three chapters", "CI/CD, AWS infrastructure, monitoring",
             "CI/CD, deployment on Vercel and a VPS, monitoring")
roles = find_table("Member", "Specific tasks")
r = rows_of(roles)
r[1][1] = ("Multi-stage Dockerfile, Docker Compose; GitHub Actions pipeline (test, image, Trivy, deploy, smoke test); deployment on "
           "Vercel and the VPS (systemd services, Caddy, PostgreSQL, SeaweedFS); Prometheus and Grafana")
r[1][2] = "Dockerfile, docker-compose.yml, ci-cd.yml, vercel.json, deploy/vps, deploy/monitoring; sections 3.4 – 3.7 of Chapter 3"
set_rows(roles, r)

# ---- chapter 1
models = find_table("Model", "Managed by the provider")
set_rows(models, [["IaaS", "Hardware, virtualization, networking", "A rented VPS: virtual CPU, RAM, disk and a public IPv4 address"],
                  ["PaaS / managed services", "Operating system, runtime, scaling, HTTPS",
                   "Vercel (static hosting, CDN, automatic HTTPS, rewrites), GitHub Actions, GHCR"],
                  ["SaaS", "The entire application", "Nimbus Drive is delivered to end users as SaaS"]])
p = clone_after(models, "Nimbus Drive combines two of these models on purpose. The web interface is a set of static files, so it is "
                        "handed to a PaaS (Vercel) that serves it from its edge network with HTTPS and no server to manage. The API, the "
                        "database and the object storage need a long-running process and a disk, so they run on an IaaS virtual machine "
                        "(the VPS), where the team controls the operating system, the services and the cost.",
                template=find_p("According to the NIST definition"))

concepts = find_table("Concept", "Meaning", "Applied in Nimbus Drive")
set_rows(concepts, [
    ["Bucket", "A container for objects, unique within the storage service", "1 bucket: nimbus (on SeaweedFS, created by the app at start-up)"],
    ["Object key", "The flat name of an object in a bucket", "owner/<uuid>, does not contain the original file name"],
    ["Access keys + SigV4", "Every request is signed with a secret key", "Random key pair generated on the VPS, known only to the app"],
    ["Private access", "No anonymous reads or writes", "SeaweedFS listens on 127.0.0.1; outside access only through Caddy with a valid signature"],
    ["Presigned URL", "Pre-signed URL that expires automatically", "File download within 15 minutes, signed for the public host nimbus-s3"],
    ["Versioning, lifecycle", "Keep old versions; clean up automatically", "Supported by the S3 API; the app relies on its own 30-day Trash instead"],
])

p = find_p("1.9.", style="Heading")
set_text(p, "1.9. Hosting platforms: Vercel and a virtual private server")
p = find_p("Infrastructure as Code describes infrastructure")
set_text(p, "**Vercel** is a PaaS for web front ends. A project is a folder of static files plus a vercel.json file; Vercel copies "
            "the files to its edge network, issues the HTTPS certificate and applies **rewrites**, so a request to /api/... on the "
            "Vercel domain can be forwarded to another server while the browser still sees a single origin. Vercel does not run "
            "long-lived Java processes or keep files on disk, so it is not a place for the Spring Boot API.")
p2 = clone_after(p, "A **virtual private server (VPS)** is a virtual machine rented by the month. On Ubuntu, **systemd** starts each "
                    "service at boot, restarts it on failure and can limit its memory and CPU; **Caddy** is a reverse proxy that "
                    "obtains Let's Encrypt certificates automatically; **ufw** and **fail2ban** keep the firewall closed except for "
                    "SSH, HTTP and HTTPS. Because the price is fixed, the cost does not grow with running hours, disks or public IP "
                    "addresses, which suits a student project that has to stay online for the defence.")
replace_in_p("The project refers to the", "the least privilege principle for IAM",
             "the least privilege principle (a dedicated system user and a database role limited to its own database)")

# ---- chapter 2
reqs = find_table("Code", "Function", "Description")
r = rows_of(reqs)
r += [["F09", "Trash", "Deleted files and folders go to the Trash; restore within 30 days or delete permanently; purged automatically"],
      ["F10", "Folder sharing", "Invite another account to a folder (accept / decline) or create a folder link; revoke at any time"],
      ["F11", "Bulk download", "Select several files and folders and download them separately or as one ZIP archive"]]
set_rows(reqs, r)
replace_in_p("Interface usability:", "clear error messages in Vietnamese", "clear error messages in English")

ucs = find_table("Code", "Use Case", "Actor")
r = rows_of(ucs)
r = [x for x in r if x[0] != "UC7"]
r += [["UC7", "Restore from Trash", "User", "Item deleted less than 30 days ago", "Item back in its folder (or in the root if the folder is gone)"],
      ["UC8", "Invite to a folder", "User", "Is the folder owner; recipient account exists", "Recipient sees the folder after accepting"],
      ["UC9", "Deploy and monitor", "DevOps", "GitHub and Vercel access; SSH for maintenance",
       "API released to the VPS, UI on Vercel; health checks and metrics"]]
set_rows(ucs, r)

ent = find_table("Entity", "Key attributes", "Business meaning")
r = rows_of(ent)
for row in r:
    if row[0] == "files":
        row[1] = "object_key (UNIQUE), size, content_type, folder_id, starred, deleted_at"
r += [["folder_invitations", "folder_id, recipient, status (UNIQUE folder_id + recipient)", "Invitation of another account to a folder"],
      ["folder_links", "token (UNIQUE), folder_id, expires_at", "Public link to a whole folder"],
      ["pending_object_deletions", "object_key, created_at", "Objects whose deletion failed; retried every 30 seconds"]]
set_rows(ent, r)
p = find_p("Folders are virtual folders")
clone_after(p, "Migration V3 adds deleted_at and trash_batch to files and folders. Deleting only sets deleted_at, so the item "
               "disappears from every list but can be restored; a scheduled job removes items older than 30 days and only then "
               "deletes their objects from storage.")

p = find_p("The four entity classes")
set_text(p, text_of(p) + " The newer features follow the same pattern: TrashService restores or purges deleted items, "
                         "FolderSharingService handles invitations and folder links, and ArchiveService streams ZIP archives "
                         "without loading whole files into memory.")

perm = find_table("Role", "Main permissions", "Limits")
set_rows(perm, [
    ["Guest (not logged in)", "Register, log in; view and download files via a valid link; view health, Swagger",
     "No access to /api/files, /api/folders, /api/me, /api/shares"],
    ["User", "Full rights over their own files, folders, links and Trash",
     "Other people's resources return 404; cannot exceed the 1 GB quota and 100 MB/file"],
    ["Invited account", "View and download a shared folder after accepting the invitation",
     "Read-only, limited to that folder; access ends when the owner removes it"],
    ["Application (system user nimbus)", "Reads and writes its own database 'nimbus' and its own S3 bucket",
     "No rights on other databases or services on the VPS; secrets in a 600-permission env file"],
    ["CI/CD pipeline", "Pushes images to GHCR; publishes the jar as a GitHub release that a timer on the VPS installs",
     "Deploys only on the main branch; GitHub holds no SSH key or server password"]])

thr = find_table("Threat", "Countermeasure")
r = rows_of(thr)
out = []
for a, b in r:
    if a.startswith("S3 credential"):
        out.append(["Credential leakage on the server", "Secrets only in /opt/nimbus/nimbus.env (chmod 600, owner nimbus); DB password, JWT "
                    "secret and S3 keys generated randomly on the VPS; DB role limited to its own database"])
    elif a.startswith("Data exposure"):
        out.append(["Data exposure in object storage", "SeaweedFS binds to 127.0.0.1; every request needs a SigV4 signature (the app key or "
                    "a 15-minute presigned URL); no anonymous access"])
    elif a.startswith("Eavesdropping"):
        out.append(["Eavesdropping", "HTTPS on every hop: browser ↔ Vercel, Vercel ↔ Caddy (Let's Encrypt) and presigned links; the app "
                    "itself listens only on 127.0.0.1"])
    else:
        out.append([a, b])
out.append(["Harm to other services on the shared VPS", "Own system user and ports, systemd MemoryMax/CPUQuota, ProtectSystem=strict, "
            "its own Caddy site file validated before reload"])
set_rows(thr, out)

dd = find_table("Column", "Type", "Constraints", "Meaning")
r = rows_of(dd)
r += [["files.deleted_at", "TIMESTAMPTZ", "Nullable", "NULL = active; otherwise in the Trash since this time"],
      ["folder_invitations.status", "VARCHAR(16)", "NOT NULL", "PENDING, ACCEPTED or DECLINED"]]
set_rows(dd, r)

api = find_table("Method", "Endpoint", "Description")
r = rows_of(api)
r += [["GET, POST, DELETE", "/api/trash, /api/trash/files|folders/{id}[/restore]", "List the Trash, restore, delete permanently"],
      ["POST, GET", "/api/folders/{id}/invitations, /api/folder-invitations[/{id}/accept|decline]", "Invite an account, list and answer invitations"],
      ["POST, GET, DELETE", "/api/folders/{id}/links, /api/folder-links/{id}", "Create, list and revoke folder links"],
      ["POST", "/api/downloads/zip", "Download selected files and folders as one ZIP"]]
set_rows(api, r)
replace_in_p("Errors are returned following", "Vietnamese-language messages", "English-language messages")

p = find_p("Write order: upload writes", style="ListBullet")
clone_after(p, "Deleting moves items to the Trash for 30 days; restoring an expired item returns 410. A folder invitation only "
               "takes effect after the recipient accepts it, and the owner can remove access at any time.")

dec = find_table("Issue", "Chosen option", "Reason", "Trade-off")
r = rows_of(dec)
out = []
for row in r:
    if row[0] == "AWS infrastructure":
        out.append(["Hosting", "Vercel for the UI, one VPS for the API, DB and storage", "Near-zero extra cost, full control, HTTPS on both sides",
                    "One VPS is a single point of failure and is shared with other projects"])
        out.append(["Front end / back end split", "Vercel rewrites /api/* to the VPS", "One origin for the browser: no CORS, the JWT never goes to another domain",
                    "Each API call takes one extra network hop"])
    else:
        out.append(row)
set_rows(dec, out)

# ---- chapter 3
for t in tables():
    if len(t.find(qn("w:tr")).findall(qn("w:tc"))) == 1 and ("docker-compose.aws.yml" in text_of(t) or "terraform/" in text_of(t)):
        code_replace(t, [("deploy/ seaweedfs/, caddy/, monitoring/, terraform/", "deploy/ seaweedfs/, caddy/, monitoring/, vps/"),
                         ("terraform/", "vps/"), ("docker-compose.aws.yml", "vercel.json"),
                         ("Auth, Me, File, Folder, Share", "Auth, Me, File, Folder, Share, Trash, Archive, FolderSharing"),
                         ("FileService, FolderService, ShareService, LoginAttemptService",
                          "FileService, FolderService, ShareService, TrashService, ArchiveService, FolderSharingService, LoginAttemptService")])

p = find_p("StorageConfig creates the S3Client")
set_text(p, "StorageConfig creates the S3Client and S3Presigner from the configuration. On the VPS, S3_ENDPOINT points to SeaweedFS at "
            "http://127.0.0.1:18333 with path-style addressing, while S3_PUBLIC_ENDPOINT is https://" + S3PUB + ", so presigned URLs "
            "are signed for the host the browser actually reaches. When S3_ENDPOINT is empty the SDK talks to Amazon S3 itself, and "
            "without access keys it falls back to **DefaultCredentialsProvider**; the same jar therefore runs on any S3-compatible "
            "service. At startup, S3ObjectStorage.ensureBucket() checks (HeadBucket) and creates the bucket if it does not exist, "
            "retrying up to 10 times at 3-second intervals to tolerate storage that starts more slowly than the application.")

feat = find_table("Function", "Implementing components", "Notes")
r = rows_of(feat)
r += [["Trash", "TrashController, TrashService", "30-day restore, hourly purge, failed object deletions retried every 30 s"],
      ["Folder invitations and folder links", "FolderSharingController, FolderSharingService", "Accept / decline, read-only access to the subtree"],
      ["ZIP download", "ArchiveController, ArchiveService", "Streams nested folders into one archive; also for shared folders"]]
set_rows(feat, r)

p = find_p("The interface is an SPA written in vanilla JavaScript")
set_text(p, "The interface is an SPA written in vanilla JavaScript with no build step (about 2,000 lines of HTML/CSS/JS). In "
            "production the files are served by Vercel; when the application runs on its own (locally or with Docker) Spring Boot "
            "serves the same files as static resources. All colors are CSS variables, so dark mode only needs to override the "
            "variables; there are no embedded scripts in the HTML, which complies with CSP; all data is escaped before rendering. "
            "Uploads use XMLHttpRequest to obtain progress events; thumbnails and previews are loaded with fetch carrying the JWT "
            "and then displayed through a blob URL. The screenshots below were taken on the deployed system.")

replace_in_p("The docker-compose.aws.yml file overrides",
             text_of(find_p("The docker-compose.aws.yml file overrides")),
             "The Compose file starts the whole stack on any machine with Docker; the team uses it for local development, and the "
             "integration tests start the same PostgreSQL and SeaweedFS images through Testcontainers. The production VPS already "
             "hosts other projects and does not run Docker, so there Nimbus Drive runs as systemd services instead (section 3.6), "
             "with the same jar and the same environment variables.")
env = find_table("Variable", "Default", "Meaning")
r = rows_of(env)
for row in r:
    if row[0].startswith("S3_ACCESS_KEY"):
        row[2] = "Random keys generated on the VPS; empty = SDK default credentials"
    if row[0] == "JWT_SECRET":
        row[2] = "Signing key ≥ 32 characters; generated randomly on the VPS (openssl rand)"
set_rows(env, r)

jobs = find_table("Job", "Trigger", "Content")
set_rows(jobs, [
    ["test", "Every push and pull request", "mvn verify: unit, API, integration (Testcontainers); stores test reports and JaCoCo coverage"],
    ["image", "After test", "Docker Buildx with GHA cache; on main, pushes to GHCR with tags latest + sha-<commit>; Trivy scan for HIGH/CRITICAL vulnerabilities"],
    ["deploy", "Push to main", "Builds the jar and publishes it, with its SHA-256, to the GitHub release named production; "
     "nimbus-update.timer on the VPS installs it within a minute. The job passes only when the live site reports the pushed commit and is healthy"]])
p = find_p("Production images are tagged by commit")
set_text(p, "Images in GHCR are tagged by commit, so every build can be traced. On the VPS the update script keeps app.jar.prev, "
            "so a release that does not become healthy is **rolled back** automatically, and an older commit can be redeployed by "
            "re-running the workflow; on Vercel the previous deployment can be promoted again with one command (vercel rollback). "
            "The pipeline applies several safe practices: a concurrency group cancels older runs; the Trivy action is pinned to a "
            "commit hash; least-privilege permissions per job; and a check that failsafe-summary.xml has skipped = 0 so that the "
            "pipeline does not give a false green when integration tests are skipped.")
sec = find_table("Type", "Name", "Purpose")
set_rows(sec, [["Workflow setting", "APP_URL", VERCEL + " – shown in the production environment and used by the smoke test"],
               ["Built-in token", "GITHUB_TOKEN", "Created by GitHub for each run; pushes the image to GHCR and uploads the release"],
               ["Release", "production", "Holds app.jar and app.jar.sha256, the build the server is meant to run"],
               ["VPS timer", "nimbus-update.timer", "Checks the release every minute, installs a new build, rolls back if unhealthy"],
               ["VPS file", "/opt/nimbus/nimbus.env", "Database, JWT and S3 secrets; stays on the server, never in GitHub"]])

# 3.6
p = find_p("3.6.", style="Heading")
set_text(p, "3.6. Deployment on Vercel and a VPS")
intro = clone_after(p, "The system is live at **" + VERCEL + "**. The split follows what each platform does well: Vercel serves the "
                       "static web interface from its edge network, and every request to /api/*, /actuator/* or Swagger is rewritten "
                       "to https://" + API + ", the Caddy site on the VPS. Because the rewrite happens on the server side, the browser "
                       "only ever talks to the Vercel origin, so no CORS rules are needed and the JWT is never sent to another domain.",
                    template=find_p("Sensitive values (the PostgreSQL password"))
res = find_table("Resource", "Configuration")
set_rows(res, [
    ["Vercel project nimbus-drive", "Serves src/main/resources/static; vercel.json defines the rewrites to the VPS and the CSP / security headers; "
     ".vercelignore uploads only the static folder"],
    ["Caddy site nimbus.caddy", API + " → 127.0.0.1:18091 (body ≤ 110 MB, /actuator/prometheus answered with 404); " + S3PUB +
     " → 127.0.0.1:18333; certificates from Let's Encrypt"],
    ["nimbus-app.service", "Java 21, -Xmx384m, user nimbus, 127.0.0.1:18091; MemoryMax 768 MB, CPUQuota 150 %, ProtectSystem=strict, restart on failure"],
    ["nimbus-s3.service", "SeaweedFS 4.52 (master, volume, filer, S3 gateway) bound to 127.0.0.1, data in /opt/nimbus/s3data, MemoryMax 400 MB"],
    ["PostgreSQL 16", "Existing cluster on the VPS; database nimbus owned by role nimbus, REVOKE ALL FROM PUBLIC, 20 connections max, "
     "scram-sha-256 over 127.0.0.1; Flyway creates the schema"],
    ["Secrets", "/opt/nimbus/nimbus.env and s3.json, chmod 600; DB password, JWT secret and S3 keys generated with openssl rand"]],
    header=["Component", "Configuration"])
def one_col(t):
    return len(t.find(qn("w:tr")).findall(qn("w:tc"))) == 1


for t in tables():
    if one_col(t) and "terraform init" in text_of(t):
        set_code(t, ["# API: push to main; CI publishes the jar and the server installs it",
                     "git push origin main",
                     "",
                     "# API by hand, if GitHub is unavailable",
                     "deploy/vps/deploy.sh heli",
                     "",
                     "# Web UI: publish the static files and rewrites",
                     "vercel deploy --prod",
                     "",
                     "# Check the live system",
                     "curl " + VERCEL + "/actuator/health      # {\"status\":\"UP\"}"])
p = find_p("Sensitive values (the PostgreSQL password")
set_text(p, "No domain name was bought for the project. Instead, the VPS hostnames use **sslip.io**, a public DNS service that "
            "resolves names such as " + API + " to the IP address written inside them; this is enough for Caddy to obtain real "
            "Let's Encrypt certificates. The VPS also runs other projects, so Nimbus Drive is kept apart from them: it has its own "
            "system user, its own directory (/opt/nimbus), its own ports bound to 127.0.0.1, memory and CPU limits in systemd, a "
            "database role that cannot open any other database, and a separate Caddy site file that is validated before Caddy "
            "reloads. Docker was deliberately not installed on this host, because Docker rewrites the firewall rules that the "
            "other services rely on.")

steps = find_table("Step", "Task")
set_rows(steps, [
    ["1", "Install Java 21, create the user nimbus and /opt/nimbus", "apt install openjdk-21-jre-headless; useradd --system nimbus"],
    ["2", "Create the database and its role", "sudo -u postgres psql: CREATE ROLE nimbus …; CREATE DATABASE nimbus OWNER nimbus"],
    ["3", "Install SeaweedFS and the two systemd units", "deploy/vps/*.service → /etc/systemd/system; systemctl enable --now nimbus-s3 nimbus-app"],
    ["4", "Add the Caddy site and reload", "deploy/vps/nimbus.caddy → /etc/caddy/sites; caddy validate; systemctl reload caddy"],
    ["5", "Enable automatic updates", "nimbus-update.sh → /opt/nimbus/bin; systemctl enable --now nimbus-update.timer"],
    ["6", "Publish the web interface", "vercel deploy --prod (vercel.json in the repository root)"],
    ["7", "Verify", VERCEL + "/actuator/health → UP; register, upload, share"]])
p = find_p("Upgrade:", style="ListBullet")
set_text(p, "**Upgrade:** a push to main runs the tests and publishes the jar; the VPS installs it by itself; the UI is republished "
            "with vercel deploy --prod; Flyway applies new migrations when the application starts.")
p = find_p("Rollback:", style="ListBullet")
set_text(p, "**Rollback:** the update script restores app.jar.prev automatically if the health check fails; vercel rollback brings "
            "back the previous UI. Data is not touched because it lives in PostgreSQL and in /opt/nimbus/s3data.")
p = find_p("Cost saving:", style="ListBullet")
set_text(p, "**Cost:** the Vercel Hobby plan is free for this project; the VPS was already rented, and Nimbus Drive adds about "
            "350 MB of RAM and a few hundred MB of disk to it.")

p = find_p("Prometheus scrapes every 15 seconds")
set_text(p, "Prometheus scrapes /actuator/prometheus every 15 seconds. On the VPS, Caddy answers that path with 404 for Internet "
            "traffic (also when it comes through Vercel), so the metrics are only reachable from the VPS itself. The Prometheus and "
            "Grafana containers and the dashboard \"Nimbus Drive – Overview\" are started with the Compose monitoring profile; in "
            "production, systemctl status and journalctl -u nimbus-app give the service state and logs.")

tests = find_table("Test suite", "Cases", "Content", "Result")
set_rows(tests, [
    ["JwtServiceTest", "3", "Token generation/parsing, wrong key, expiry", "Passed"],
    ["UnitTests", "4", "File name sanitization, file classification, share token, login lockout", "Passed"],
    ["S3ObjectStorageTest", "1", "Permanent deletion removes only the exact key across versions", "Passed"],
    ["ApiFlowTest (MockMvc + H2)", "19", "Endpoint protection, validation, login lockout, file lifecycle, user isolation, quota, folders, "
     "ZIP download, Trash (restore, expiry, purge), share links, folder invitations and links, XSS prevention, presign, health", "Passed"],
    ["PostgresMigrationIT", "3", "Flyway + JPA, folder sharing and Trash on real PostgreSQL 16", "Passed (CI)"],
    ["S3ObjectStorageIT", "3", "Put/Get/Delete, presigned URL, idempotent bucket creation on real SeaweedFS", "Passed (CI)"]])
p = find_p("22/22 test cases passed")
set_text(p, "**33/33 test cases passed** on GitHub Actions; the 27 unit and API cases that run without Docker reach about 85% line "
            "coverage (JaCoCo). The deployed system at " + VERCEL + " was then tested end to end over the Internet:")
chk = find_table("Check on AWS", "Result")
set_rows(chk, [
    ["Register, upload and download over HTTPS through Vercel", "Passed, downloaded content identical to the original file"],
    ["Upload a 50 MB file through Vercel to the VPS", "Passed (201 Created, about 9 seconds)"],
    ["Object stored in SeaweedFS under owner/uuid", "Passed"],
    ["Presigned URL downloads directly from nimbus-s3", "Passed, content identical"],
    ["Public share link without logging in", "Passed (information and download)"],
    ["Delete → Trash → restore; ZIP download of a folder", "Passed"],
    ["API without a token / /actuator/prometheus from outside", "401 / 404 as designed"],
    ["Other websites on the same VPS after the deployment", "Still responding normally"]], header=["Check on the live system", "Result"])

inc = find_table("Incident", "Root cause", "Resolution", "Lesson learned")
r = rows_of(inc)
keep = [x for x in r if not (x[0].startswith("App in the container") or x[0].startswith("Server could not pull"))]
keep.insert(2, ["The backend could not be hosted on Vercel", "Vercel runs static sites and short serverless functions, not a Java "
                "process with a disk", "Static UI on Vercel, API on the VPS, joined by rewrites", "Choose the platform per component"])
keep.insert(3, ["SeaweedFS would not start on the VPS", "Its default port 9333 was already used by another program on the shared server",
                "Moved every SeaweedFS port to 18xxx/19xxx and bound them to 127.0.0.1", "Check listening ports before deploying to a shared host"])
keep.insert(4, ["No domain name for HTTPS", "Let's Encrypt needs a hostname, not a bare IP", "sslip.io hostnames + automatic certificates in Caddy",
                "HTTPS is possible without buying a domain"])
set_rows(inc, keep)

cost = find_table("Component", "How it is charged", "How to optimize")
set_rows(cost, [
    ["Vercel (Hobby plan)", "Free: static hosting, CDN, HTTPS, rewrites", "Keep the UI static, no serverless functions"],
    ["VPS (4 vCPU, 4 GB RAM, 30 GB disk)", "Fixed monthly rent, already paid for other projects", "systemd limits keep Nimbus Drive within about 1.2 GB of RAM"],
    ["Domain and TLS", "sslip.io + Let's Encrypt: free", "Buy a domain later if needed"],
    ["GitHub Actions, GHCR", "Within the free allowance for public repos", "Buildx cache"]])
p = find_p("Unit prices vary by region")
set_text(p, "Usage-based cloud billing charges for running hours, disks, public IP addresses and outgoing traffic, so a demo that "
            "must stay online for weeks keeps costing money. With a static front end on Vercel and a fixed-price VPS, the cost of "
            "keeping Nimbus Drive online is predictable and, for this project, effectively zero.")

# ---- conclusion
res2 = find_table("Objective", "Result")
r = rows_of(res2)
out = []
for a, b in r:
    if a.startswith("Fully featured"):
        b = "Completed F01–F11 (including Trash, folder sharing and ZIP download), responsive interface, light/dark mode, 44 REST endpoints"
    elif a.startswith("S3-compatible"):
        b = "Runs with SeaweedFS locally and in production, and with any S3-compatible service such as Amazon S3, without code changes; presigned URLs"
    elif a.startswith("Automated CI/CD"):
        b = "Pipeline test → image → scan → push → deploy → smoke test; 33/33 test cases passed"
    elif a.startswith("AWS infrastructure"):
        a, b = "Real deployment", ("Web UI on Vercel; API, PostgreSQL and SeaweedFS on a VPS as isolated systemd services; HTTPS on both; live at " + VERCEL)
    out.append([a, b])
set_rows(res2, out)
p = find_p("Through the project, the team applied")
set_text(p, "Through the project, the team applied the core knowledge of cloud computing: the IaaS/PaaS/SaaS models (Vercel as PaaS, "
            "the VPS as IaaS), object storage, containerization, least-privilege access, deployment automation and monitoring; and "
            "also learned from real incidents when deploying to a shared Internet-facing server.")
p = find_p("PostgreSQL runs in a container on the same EC2", style="ListBullet")
set_text(p, "The API, PostgreSQL and SeaweedFS run on one VPS that is shared with other projects – a single point of failure; "
            "there is no automatic backup yet.")
p = find_p("The AWS deployment uses only HTTP", style="ListBullet")
set_text(p, "The VPS hostnames come from sslip.io instead of an owned domain, and every upload passes through both Vercel and the "
            "VPS, which is slower for large files than a direct upload to storage.")
fut = find_table("Direction", "Description", "Priority")
r = rows_of(fut)
out = []
for row in r:
    if row[0].startswith("Trash"):
        row = ["File versions", "Keep earlier versions of a file and restore them", "High"]
    elif row[0].startswith("Managed infrastructure"):
        row = ["Higher availability", "Managed PostgreSQL with automatic backups, a second server or a container platform, replicated object storage", "Medium"]
    elif row[0].startswith("Internal sharing"):
        row = ["Richer sharing", "Edit permission for invited users, password-protected links", "Medium"]
    elif row[0].startswith("Operations"):
        row = ["Operations", "Alertmanager alerts, centralized logging, staging environment, own domain name, nightly backups", "Low"]
    out.append(row)
set_rows(fut, out)

# ---- references
p = find_p("HashiCorp", contains=True)
set_text(p, ("[9] " if text_of(p).lstrip().startswith("[") else "") + "Vercel, “Vercel documentation” – Project configuration (vercel.json), Rewrites, vercel.com/docs.")
p = find_p("Testcontainers for Java", contains=True)
pre = "[16] " if text_of(p).lstrip().startswith("[") else ""
p = clone_after(p, pre + "Caddy, “Caddy documentation” – Automatic HTTPS, reverse_proxy, caddyserver.com/docs.")
clone_after(p, ("[17] " if pre else "") + "systemd, “systemd.exec and systemd.resource-control” – freedesktop.org/software/systemd/man.")

# =================================================================== FIGURES
pics = pic_paras()
# pics[0], pics[1] = logos on the two cover pages
diagrams = ["architecture", "layers", "usecase", "erd", "class_diagram", "activity_upload", "activity_share", "sequence",
            "auth_flow", "share_state", "state_login", "defense"]
screens = ["01-login", "02-grid", "03-photos", "04-preview", "05-list", "06-menu", "07-share", "09-shared", "13-dark",
           "14-public", "15-swagger", "18-mobile-set"]
# three phone screens side by side
shots3 = [Image.open(os.path.join(SCR, n + ".png")).convert("RGB")
          for n in ("16-mobile-home", "16-mobile", "16-mobile-preview")]
gap = 48
trio = Image.new("RGB", (sum(i.width for i in shots3) + gap * 2, shots3[0].height), "white")
x = 0
for im in shots3:
    trio.paste(im, (x, 0))
    x += im.width + gap
trio.save(os.path.join(SCR, "18-mobile-set.png"))
idx = 2
for name in diagrams:
    p, rid = pics[idx]; idx += 1
    replace_image(p, rid, os.path.join(FIG, name + ".png"), max_h=8500000 if name.startswith("activity") else MAX_H)
for name in screens:
    p, rid = pics[idx]; idx += 1
    replace_image(p, rid, os.path.join(SCR, name + ".png"), max_h=6800000 if name == "18-mobile-set" else MAX_H)
    if name == "18-mobile-set":
        set_caption(caption_p(p), "The phone layout: file list, a folder and a photo preview")
    if name == "07-share":
        set_caption(caption_p(p), "Dialog for creating a time-limited share link")
    if name == "09-shared":
        set_caption(caption_p(p), "Managing shared links")
        share_cap = caption_p(p)
p, rid = pics[idx]; idx += 1
replace_image(p, rid, os.path.join(FIG, "cicd.png"))
p, rid = pics[idx]; idx += 1
replace_image(p, rid, os.path.join(FIG, "deployment.png"))
set_caption(caption_p(p), "Deployment architecture on Vercel and the VPS")
assert idx == len(pics), (idx, len(pics))

pic_tpl = pics[14][0]
cap_tpl = caption_p(pic_tpl)
c = add_figure_after(share_cap, pic_tpl, cap_tpl, os.path.join(SCR, "08-folder-share.png"),
                     "Sharing a folder: invite an account or create a folder link")
c = add_figure_after(c, pic_tpl, cap_tpl, os.path.join(SCR, "10-incoming-card.png"), "Pending invitation in “Shared with me”")
c = add_figure_after(c, pic_tpl, cap_tpl, os.path.join(SCR, "11-trash.png"), "Trash with restore and permanent delete")
c = add_figure_after(c, pic_tpl, cap_tpl, os.path.join(SCR, "12-zip.png"), "Selecting several files to download as one ZIP")
c = add_figure_after(c, pic_tpl, cap_tpl, os.path.join(SCR, "17-video.png"), "Playing an uploaded video in the browser")

# the repo variable that switches deployment on
for el in body.iter(qn("w:t")):
    if el.text and "DEPLOY_ENABLED" in el.text and "VPS_DEPLOY_ENABLED" not in el.text:
        el.text = el.text.replace("DEPLOY_ENABLED", "VPS_DEPLOY_ENABLED")

# =================================================================== STUDENT IDS
hits = 0
for t in body.iter(qn("w:t")):
    if t.text and "23IT.069" in t.text:
        t.text = t.text.replace("23IT.069", "23IT.B069")
        hits += 1
print("student id fixes:", hits)

# =================================================================== TABLE CAPTIONS
CAPTIONS = [
    (("Member", "Student ID"), "Team members and main roles"),
    (("Member", "Specific tasks"), "Detailed task assignment"),
    (("Model", "Managed by the provider"), "Cloud service models applied in the project"),
    (("Criterion",), "Comparison of block, file and object storage"),
    (("Concept", "Applied in Nimbus Drive"), "Object storage concepts and how Nimbus Drive uses them"),
    (("Code", "Function"), "Functional requirements"),
    (("Code", "Use Case"), "Specification of the core use cases"),
    (("Entity", "Key attributes"), "Main database tables"),
    (("Role", "Main permissions"), "Permission matrix"),
    (("Threat", "Countermeasure"), "Threats and countermeasures"),
    (("Column", "Constraints"), "Condensed data dictionary"),
    (("Method", "Endpoint"), "Main REST API endpoints"),
    (("Code", "When"), "HTTP status codes used by the API"),
    (("Issue", "Chosen option"), "Key design decisions and trade-offs"),
    (("Function", "Implementing components"), "Implemented features and their components"),
    (("Service", "Image"), "Docker Compose services"),
    (("Variable", "Default"), "Main environment variables"),
    (("Job", "Trigger"), "GitHub Actions jobs"),
    (("Type", "Name", "Purpose"), "Settings used for automatic deployment"),
    (("Component", "Configuration"), "Production components on Vercel and the VPS"),
    (("Step", "Task"), "First deployment steps"),
    (("Chart", "Metric source"), "Grafana dashboard panels"),
    (("Test suite",), "Automated test suites"),
    (("Check on the live system",), "End-to-end checks on the live deployment"),
    (("Incident",), "Incidents encountered and lessons learned"),
    (("Component", "How it is charged"), "Operating costs"),
    (("Objective", "Result"), "Results against the objectives"),
    (("Direction",), "Future development directions"),
]


def make_table_caption(text):
    cap = copy.deepcopy(cap_tpl)
    for b in cap.findall(qn("w:bookmarkStart")) + cap.findall(qn("w:bookmarkEnd")):
        cap.remove(b)
    ppr = cap.find(qn("w:pPr"))
    sp = ppr.find(qn("w:spacing"))
    sp.set(qn("w:before"), "200"); sp.set(qn("w:after"), "80")
    ppr.insert(1, doc.element.makeelement(qn("w:keepNext"), {}))
    for t in cap.iter(qn("w:t")):
        if t.text == "Figure ":
            t.text = "Table "
    for it in cap.iter(qn("w:instrText")):
        it.text = it.text.replace("SEQ Figure", "SEQ Table")
    runs = [r for r in cap.findall(qn("w:r")) if r.find(qn("w:t")) is not None]
    runs[-1].find(qn("w:t")).text = ". " + text
    return cap


done = 0
for t in tables():
    first = t.find(qn("w:tr"))
    cells = [text_of(c).strip() for c in first.findall(qn("w:tc"))]
    if len(cells) < 2 or cells[0] in ("Team members", "No."):
        continue
    for keys, cap in CAPTIONS:
        if all(k in cells for k in keys):
            t.addprevious(make_table_caption(cap))
            done += 1
            break
    else:
        raise KeyError("no caption for table " + str(cells))
assert done == len(CAPTIONS), (done, len(CAPTIONS))

# =================================================================== LIST OF TABLES + TOC title
lof_h = find_p("LIST OF FIGURES", style="Heading1")
abbr_h = find_p("LIST OF ABBREVIATIONS", style="Heading1")
lot_h = copy.deepcopy(lof_h)
for b in lot_h.findall(qn("w:bookmarkStart")) + lot_h.findall(qn("w:bookmarkEnd")):
    lot_h.remove(b)
set_text(lot_h, "LIST OF TABLES")
abbr_h.addprevious(lot_h)
fld = doc.element.makeelement(qn("w:p"), {})
ppr = copy.deepcopy(lof_h.getnext().find(qn("w:pPr")))
fld.append(ppr)
for kind, val in (("begin", None), ("instr", ' TOC \\h \\z \\c "Table" '), ("separate", None), ("text", "(updated in Word)"), ("end", None)):
    r = doc.element.makeelement(qn("w:r"), {})
    if kind == "instr":
        e = doc.element.makeelement(qn("w:instrText"), {}); e.text = val
        e.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    elif kind == "text":
        e = doc.element.makeelement(qn("w:t"), {}); e.text = val
    else:
        e = doc.element.makeelement(qn("w:fldChar"), {qn("w:fldCharType"): kind})
    r.append(e)
    fld.append(r)
abbr_h.addprevious(fld)

# The TOC title was a "toc 1" paragraph typed as "tABLE OF CONTENTS": make it a real, centered title that is not
# part of the TOC itself.
for p in body.iter(qn("w:p")):
    if text_of(p).strip() == "tABLE OF CONTENTS":
        ppr = p.find(qn("w:pPr"))
        for e in list(ppr):
            ppr.remove(e)
        ppr.append(doc.element.makeelement(qn("w:pageBreakBefore"), {}))
        sp = doc.element.makeelement(qn("w:spacing"), {qn("w:before"): "0", qn("w:after"): "240"})
        ppr.append(sp)
        ppr.append(doc.element.makeelement(qn("w:jc"), {qn("w:val"): "center"}))
        rpr = doc.element.makeelement(qn("w:rPr"), {})
        rpr.append(doc.element.makeelement(qn("w:b"), {}))
        rpr.append(doc.element.makeelement(qn("w:sz"), {qn("w:val"): "32"}))
        set_text(p, "TABLE OF CONTENTS", rpr=rpr)
        # keep any lastRenderedPageBreak out
        break


# ---- consistent TOC / list styles: 13 pt Times New Roman, clear indents, dotted right tab
from docx.shared import Pt, Cm
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER


def tune(name, bold, indent_cm, before_pt, caps=False):
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    st.font.size = Pt(13)
    st.font.bold = bold
    st.font.all_caps = caps
    pf = st.paragraph_format
    pf.left_indent = Cm(indent_cm)
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(before_pt)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.15
    ts = pf.tab_stops
    for t in list(ts):
        ts._pPr.tabs.remove(t._tab) if False else None
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if name == "toc 1":
        ts.add_tab_stop(Cm(3.0))
        pf.left_indent = Cm(3.0)
        pf.first_line_indent = Cm(-3.0)
    ts.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)


tune("toc 1", True, 0, 6, caps=True)
tune("toc 2", False, 0.6, 0)
tune("toc 3", False, 1.2, 0)
tune("table of figures", False, 0, 0)
# drop direct run formatting inside the old TOC/list entries so the styles apply after the update
for p in body.iter(qn("w:p")):
    if style_of(p).lower().startswith(("toc", "tableoffigures")):
        for rpr in p.iter(qn("w:rPr")):
            for tag in ("w:sz", "w:szCs", "w:rFonts", "w:b", "w:bCs", "w:caps"):
                for e in rpr.findall(qn(tag)):
                    rpr.remove(e)
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            for tag in ("w:jc", "w:ind"):
                for e in ppr.findall(qn(tag)):
                    ppr.remove(e)

# ---- final sanity check: no AWS deployment wording left
leftover = []
for p in body.iter(qn("w:p")):
    t = text_of(p)
    for bad in ("EC2", "Terraform", "terraform", "Elastic IP", "IAM role", "instance profile", "on AWS", "AWS infrastructure",
                "ap-southeast", "Sydney", "IMDS", "Vietnamese"):
        if bad in t and not style_of(p).lower().startswith("toc") and "TableofFigures" not in style_of(p):
            leftover.append((bad, t[:110]))
doc.save(DST)
print("saved", DST)
for x in leftover:
    print("LEFTOVER", x)

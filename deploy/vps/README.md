# Production deployment: one VPS

| Part | Where | File |
|---|---|---|
| Web UI + API (one Spring Boot jar) | VPS, systemd `nimbus-app`, 127.0.0.1:18091 | `nimbus-app.service` |
| Object storage (SeaweedFS, S3 API) | VPS, systemd `nimbus-s3`, 127.0.0.1:18333 | `nimbus-s3.service`, `s3.json.example` |
| PostgreSQL 16 | VPS, existing cluster, database `nimbus` + role `nimbus` | - |
| HTTPS | Caddy on the VPS (Let's Encrypt) | `nimbus.caddy`, then `nimbus-domain.caddy` |

Address: `https://nimbusdrive.cv`; presigned download links use `https://files.nimbusdrive.cv`.
The web pages and the API come from the same origin, so no CORS is involved.

## Turning the domain on

At the DNS provider of `nimbusdrive.cv`, add two A records (no AAAA records):

| Name | Value |
|---|---|
| `@` | `103.130.219.114` |
| `files` | `103.130.219.114` |

Nothing else to do: `nimbus-domain.sh` runs every minute, and once both names resolve to the server it
installs `nimbus-domain.caddy`, waits for the certificates and switches `S3_PUBLIC_ENDPOINT`
(`journalctl -u nimbus-update`). Until then, and as a fallback afterwards, the site answers on
`https://nimbus.103-130-219-114.sslip.io`.

Isolation from the other services on the VPS: system user `nimbus`, everything under `/opt/nimbus`,
ports bound to 127.0.0.1 only, `MemoryMax`/`CPUQuota`/`ProtectSystem=strict` in the units, a database
role that owns only its own database, and a separate Caddy site file.

## First install (as root on the VPS)

```bash
apt-get install -y --no-install-recommends openjdk-21-jre-headless
useradd --system --home-dir /opt/nimbus --shell /usr/sbin/nologin nimbus
mkdir -p /opt/nimbus/bin /opt/nimbus/s3data /opt/nimbus/logs
# SeaweedFS 4.52 binary -> /opt/nimbus/bin/weed (github.com/seaweedfs/seaweedfs/releases)
sudo -u postgres psql -c "CREATE ROLE nimbus LOGIN PASSWORD '...' CONNECTION LIMIT 20;" \
                      -c "CREATE DATABASE nimbus OWNER nimbus;" -c "REVOKE ALL ON DATABASE nimbus FROM PUBLIC;"
# /opt/nimbus/nimbus.env and /opt/nimbus/s3.json from the *.example files (chmod 600, owner nimbus)
cp nimbus-*.service /etc/systemd/system/ && systemctl daemon-reload
systemctl enable --now nimbus-s3 nimbus-app
chown root:root /opt/nimbus /opt/nimbus/bin   # holds scripts that run as root
install -m 755 nimbus-update.sh nimbus-domain.sh /opt/nimbus/bin/ && cp nimbus-domain.caddy /opt/nimbus/
cp nimbus-update.timer /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now nimbus-update.timer
cp nimbus.caddy /etc/caddy/sites/ && caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy
```

## Releases

- Automatic (web pages and API together): a push to `main` makes GitHub Actions publish the jar to the `production` release; `nimbus-update.timer` installs it within a minute and rolls back if `/actuator/health` is not UP (`journalctl -u nimbus-update`).
- By hand: `deploy/vps/deploy.sh`. The jar stays until the next push.

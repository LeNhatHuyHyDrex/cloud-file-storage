#!/usr/bin/env bash
# Runs on the VPS (root, after nimbus-update.sh, every minute). Does nothing until BOTH
# nimbusdrive.cv and files.nimbusdrive.cv resolve to this server. Then it turns the domain on:
# Caddy gets certificates, and download links move to files.nimbusdrive.cv. Runs once.
set -euo pipefail
DOMAIN=nimbusdrive.cv
IP=103.130.219.114
SITE=/etc/caddy/sites/nimbus.caddy
NEW=/opt/nimbus/nimbus-domain.caddy
ENV=/opt/nimbus/nimbus.env

grep -q "^S3_PUBLIC_ENDPOINT=https://files.$DOMAIN\$" "$ENV" && exit 0    # already switched
for host in "$DOMAIN" "files.$DOMAIN"; do
  [[ $(getent ahosts "$host" | awk '{print $1}' | sort -u) == "$IP" ]] || exit 0   # DNS not ready
done

if ! cmp -s "$NEW" "$SITE"; then
  cp -p "$SITE" /opt/nimbus/nimbus.caddy.before-domain
  cp "$NEW" "$SITE"
  if ! { caddy validate --config /etc/caddy/Caddyfile >/dev/null 2>&1 && systemctl reload caddy; }; then
    cp -p /opt/nimbus/nimbus.caddy.before-domain "$SITE"
    echo "Caddy rejected the domain config; left the old one in place"
    exit 1
  fi
fi

# wait for both certificates; any HTTP status is fine, a TLS failure is not
for host in "$DOMAIN" "files.$DOMAIN"; do
  curl -s -m 10 -o /dev/null "https://$host/" || { echo "certificate for $host not ready yet"; exit 0; }
done

sed -i "s|^S3_PUBLIC_ENDPOINT=.*|S3_PUBLIC_ENDPOINT=https://files.$DOMAIN|" "$ENV"
systemctl restart nimbus-app
echo "$DOMAIN is live"

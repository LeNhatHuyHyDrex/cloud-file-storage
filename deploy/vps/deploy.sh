#!/usr/bin/env bash
# Build the jar, ship it to the VPS, restart the service and roll back if the health check fails.
# Usage: deploy/vps/deploy.sh [ssh-host]      (default host alias: heli)
set -euo pipefail
HOST="${1:-heli}"
cd "$(dirname "$0")/../.."
./mvnw -B -q -DskipTests package
scp -q target/cloud-file-storage-0.0.1-SNAPSHOT.jar "$HOST":/tmp/nimbus-app.jar
ssh "$HOST" 'bash -s' <<'REMOTE'
set -e
cd /opt/nimbus
[ -f app.jar ] && cp -p app.jar app.jar.prev
install -o nimbus -g nimbus -m 644 /tmp/nimbus-app.jar app.jar && rm -f /tmp/nimbus-app.jar
systemctl restart nimbus-app
for i in $(seq 1 30); do
  if curl -fs http://127.0.0.1:18091/actuator/health | grep -q UP; then echo "Deploy OK"; exit 0; fi
  sleep 3
done
echo "Health check failed, rolling back"
[ -f app.jar.prev ] && cp -p app.jar.prev app.jar && systemctl restart nimbus-app
journalctl -u nimbus-app -n 50 --no-pager
exit 1
REMOTE

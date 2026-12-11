#!/usr/bin/env bash
# Runs on the VPS (root, from nimbus-update.timer). Switches to the build that GitHub Actions
# published, restarts the app and goes back to the previous jar if it does not become healthy.
# A build is tried once, so a jar installed by hand with deploy.sh stays until the next push.
set -euo pipefail
BASE=https://github.com/LeNhatHuyHyDrex/cloud-file-storage/releases/download/production
cd /opt/nimbus

want=$(curl -fsSL -m 30 "$BASE/app.jar.sha256" | cut -d' ' -f1) || exit 0   # nothing published yet
[[ $want =~ ^[0-9a-f]{64}$ ]] || { echo "unexpected checksum file"; exit 1; }
[[ -f release.sha && $want == "$(cat release.sha)" ]] && exit 0

tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
curl -fsSL -m 600 -o "$tmp" "$BASE/app.jar"
echo "$want  $tmp" | sha256sum -c --quiet          # half-uploaded release: try again next minute

cp -p app.jar app.jar.prev
install -o nimbus -g nimbus -m 644 "$tmp" app.jar
echo "$want" > release.sha
systemctl restart nimbus-app
for _ in $(seq 1 30); do
  sleep 3
  if curl -fs http://127.0.0.1:18091/actuator/health | grep -q UP; then echo "now running $want"; exit 0; fi
done
cp -p app.jar.prev app.jar
systemctl restart nimbus-app
echo "health check failed, rolled back from $want"
exit 1

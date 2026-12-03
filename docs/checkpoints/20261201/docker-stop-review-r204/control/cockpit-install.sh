#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
id=$(cat "$r/evidence/id")
test "$(cat "$r/evidence/build-installer.exit")" = 0
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}}' "$id")" = r204-docker-stop-review
p=("$r"/artifacts/*.deb)
pin=$(shasum -a 256 "${p[0]}" | cut -d' ' -f1)
test -n "$(grep -F "$pin" "$r/evidence/installer-build.log")"
deps="$r/../transport-business-r165"
docker exec "$id" sh -ec 'test ! -e /srv/yofc-r204/cockpit-full-deps; test ! -e /usr/lib/kura-management-console/installer.py'
docker cp "$deps/cockpit-full-deps" "$id:/srv/yofc-r204/cockpit-full-deps"
docker cp "$deps/evidence/cockpit-full-deps.sha256" "$id:/srv/yofc-r204/cockpit-full-deps/SHA256SUMS"
docker cp "${p[0]}" "$id:/srv/yofc-r204/cockpit-full-deps/installer.deb"
docker exec "$id" bash -ec '
cd /srv/yofc-r204/cockpit-full-deps
sha256sum --status --strict -c SHA256SUMS
printf "%s  installer.deb\n" "$1" | sha256sum --check
DEBIAN_FRONTEND=noninteractive APT_CONFIG=/srv/yofc-r204/offline-apt.conf apt-get --no-install-recommends install -y /srv/yofc-r204/cockpit-full-deps/*.deb
test -z "$(dpkg --audit)"
useradd -m -G sudo -s /bin/bash r204admin
openssl req -new -x509 -newkey rsa:2048 -nodes -days 5 -subj /CN=localhost -addext subjectAltName=DNS:localhost,IP:127.0.0.1 -keyout /etc/cockpit/ws-certs.d/99-r204.key -out /etc/cockpit/ws-certs.d/99-r204.cert >/dev/null 2>&1
chmod 600 /etc/cockpit/ws-certs.d/99-r204.key
systemctl enable --now cockpit.socket
dpkg-query -W cockpit-ws cockpit-bridge kura-management-console-installer
' -- "$pin"
umask 077
openssl rand -hex 24 > "$r/private/admin-password"
{ printf 'r204admin:'; cat "$r/private/admin-password"; } | docker exec -i "$id" chpasswd
docker exec "$id" cat /etc/cockpit/ws-certs.d/99-r204.cert > "$r/evidence/cockpit.pem"
openssl x509 -in "$r/evidence/cockpit.pem" -pubkey -noout | openssl pkey -pubin -outform DER | openssl dgst -sha256 -binary | openssl base64 -A > "$r/evidence/cockpit-spki.txt"

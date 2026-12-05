#!/usr/bin/env bash
set -euo pipefail
umask 077
cd /srv/yofc-r296/material
mapfile -t identity < identity.txt
test "$(stat -c '%d:%i' /)" = "${identity[0]}"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "${identity[1]}"
test "$(cat /proc/sys/kernel/random/boot_id)" = "${identity[2]}"
test "$(hostname)" = yofc-artemis-retention-r296-20261205
test ! -e tls-private
test ! -e /etc/kura/r296-artemis
test ! -e /opt/eclipse/kura/user/r296-artemis
mkdir -m 700 tls-private
cd tls-private
openssl rand -hex 20 > stores.pass
openssl rand -hex 20 > mqtt.pass
printf 'r296-boot-retained-%s' "$(openssl rand -hex 16)" > retained.payload
openssl req -new -x509 -newkey rsa:2048 -nodes -days 7 -sha256     -subj '/CN=R296 Isolated MQTT Test CA' -addext 'basicConstraints=critical,CA:TRUE'     -addext 'keyUsage=critical,keyCertSign,cRLSign' -keyout ca.key -out ca.pem > crypto.log 2>&1
printf '[leaf]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,IP:127.0.0.1\n' > server.ext
printf '[leaf]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n' > client.ext
for role in server client; do
    serial=2
    if test "$role" = client; then serial=3; fi
    openssl req -new -newkey rsa:2048 -nodes -subj "/CN=R296 Synthetic MQTT $role"       -keyout "$role.key" -out "$role.csr" >> crypto.log 2>&1
    openssl x509 -req -in "$role.csr" -CA ca.pem -CAkey ca.key -set_serial "$serial"       -days 7 -sha256 -extfile "$role.ext" -extensions leaf -out "$role.pem" >> crypto.log 2>&1
done
openssl verify -purpose sslserver -CAfile ca.pem server.pem
openssl verify -purpose sslclient -CAfile ca.pem client.pem
openssl pkcs12 -export -name r296-server -in server.pem -inkey server.key -certfile ca.pem     -out broker-key.p12 -passout file:stores.pass
keytool -importcert -noprompt -alias r296-casigner -file ca.pem -keystore broker-trust.p12     -storetype PKCS12 -storepass:file stores.pass >> crypto.log 2>&1
install -d -m 0750 -o root -g kurad /etc/kura/r296-artemis
install -m 0640 -o root -g kurad broker-key.p12 broker-trust.p12 /etc/kura/r296-artemis/
install -d -m 0700 -o kurad -g kurad /opt/eclipse/kura/user/r296-artemis
printf 'Private PKCS12 stores are installed under a read-only Main path.\n'
for role in ca server client; do
    printf '%s ' "$role"
    openssl x509 -in "$role.pem" -noout -fingerprint -sha256
done

#!/usr/bin/env bash
set -euo pipefail
umask 077
phase="${1:?seed, missing or restored}"
test "$phase" = seed || test "$phase" = missing || test "$phase" = restored
cd /srv/yofc-r296/material
mapfile -t site < identity.txt
test "$(stat -c '%d:%i' /)" = "${site[0]}"
test "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "${site[1]}"
test "$(hostname)" = yofc-artemis-retention-r296-20261205
pid=$(systemctl show -p MainPID --value kura.service)
test "$pid" -gt 1
iport=28983
listen() { ss -H -ltnp "sport = :$iport"; }
if test "$phase" = missing; then
    test -z "$(listen)"
    test ! -e /opt/eclipse/kura/siblings/artemis
    printf 'Artemis provider and loopback MQTT listener are absent, Core MainPID=%s\n' "$pid"
    exit 0
fi
for attempt in $(seq 1 45); do
    if listen | grep -F "pid=$pid," > "$phase.mqtt-listener.txt"; then break; fi
    sleep 1
done
test -s "$phase.mqtt-listener.txt"
cat "$phase.mqtt-listener.txt"
t=/srv/yofc-r296/material/tls-private
openssl s_client -connect "127.0.0.1:$iport" -verify_ip 127.0.0.1     -verify_return_error -CAfile "$t/ca.pem" -cert "$t/client.pem" -key "$t/client.key"     -showcerts -tls1_2 </dev/null > "$phase.mqtt-tls.txt" 2> "$phase.mqtt-tls.err"
grep -F 'Verification: OK' "$phase.mqtt-tls.txt"
openssl x509 -in "$phase.mqtt-tls.txt" -outform DER | sha256sum | cut -d' ' -f1 > "$phase.mqtt-public-leaf.sha256"
openssl x509 -in "$t/server.pem" -outform DER | sha256sum | cut -d' ' -f1 | cmp - "$phase.mqtt-public-leaf.sha256"
if test "$phase" = restored; then cmp seed.mqtt-public-leaf.sha256 restored.mqtt-public-leaf.sha256; fi
printf 'MQTT peer certificate SHA-256 '; cat "$phase.mqtt-public-leaf.sha256"
tls=(--cafile "$t/ca.pem" --tls-version tlsv1.2)
both=("${tls[@]}" --cert "$t/client.pem" --key "$t/client.key")
topic=r296/lifecycle/retained/20261205
mkdir -p "$t/client-options" "$t/negative-options"
if test ! -e "$t/client-options/mosquitto_pub"; then
    printf '%s\n' '-u r296-client' "-P $(cat "$t/mqtt.pass")" > "$t/client-options/mosquitto_pub"
    cp "$t/client-options/mosquitto_pub" "$t/client-options/mosquitto_sub"
fi
rc=0
env XDG_CONFIG_HOME="$t/negative-options" timeout 10 mosquitto_pub -h 127.0.0.1 -p "$iport" "${tls[@]}"     -V mqttv311 -q 1 -u r296-client -P fixture-reject -t r296/lifecycle/negative -n > "$phase.mqtt-missing-cert.txt" 2>&1 || rc=$?
test "$rc" != 0 && test "$rc" != 124
grep -Eiq 'error|alert|certificate|tls' "$phase.mqtt-missing-cert.txt"
printf 'Mutual TLS rejects no client certificate, client_exit=%s\n' "$rc"
rc=0
env XDG_CONFIG_HOME="$t/negative-options" timeout 10 mosquitto_pub -h 127.0.0.1 -p "$iport" "${both[@]}"     -V mqttv311 -q 1 -u r296-client -P fixture-reject -t r296/lifecycle/negative -n > "$phase.mqtt-wrong-login.txt" 2>&1 || rc=$?
test "$rc" != 0 && test "$rc" != 124
grep -Eiq 'not auth|authori[sz]|bad user|password|refused' "$phase.mqtt-wrong-login.txt"
printf 'MQTT rejects wrong application password after mTLS, client_exit=%s\n' "$rc"

export XDG_CONFIG_HOME="$t/client-options"
if test "$phase" = seed; then
    test ! -e seed.publish-dispatch
    date --iso-8601=seconds > seed.publish-dispatch
    timeout 15 mosquitto_pub -h 127.0.0.1 -p "$iport" "${both[@]}" -V mqttv311 -q 1 -r -t "$topic" -s         < "$t/retained.payload"
    printf 'Initial publish QoS 1 with RETAIN acknowledged\n'
fi
timeout 18 mosquitto_sub -h 127.0.0.1 -p "$iport" "${both[@]}" -V mqttv311 -q 1 -C 1 -W 10     -t "$topic" -F '%r|%q|%p' > "$phase.mqtt-retained-private.txt"
python3 - "$phase" <<'PY'
import hashlib,sys
from pathlib import Path
sample = Path('tls-private/retained.payload').read_bytes()
data = Path(sys.argv[1]+'.mqtt-retained-private.txt').read_bytes()
assert data == b'1|1|' + sample + b'\n'
print('MQTT retained=1 QoS=1 payload SHA-256', hashlib.sha256(sample).hexdigest())
PY
test "$(systemctl show -p MainPID --value kura.service)" = "$pid"

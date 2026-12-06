#!/bin/bash
# Create a fresh Ubuntu 26.04 ARM64 Parallels VM for the clock broker positive proof (user-authorised on 2026-12-05).
set -euo pipefail
umask 077
S="/Users/heyoulin/iot-kura-develop/git/.management-restart-20261201/clock-broker-parallels-r346"; C="$S/control"; R="$C/record.sh"
name='YOFC Clock Broker ARM64 R346 20261206'
prlctl list -a -o uuid,status,name --no-header > "$S/evidence/parallels-before.txt"
! grep -Fq -- "$name" "$S/evidence/parallels-before.txt"
df -k / | tail -1 | awk '{print "host_avail_KiB_before\t"$4}' > "$S/evidence/space.tsv"
$R parallels-create prlctl create "$name" --distribution ubuntu --dst "$S/parallels"
$R parallels-info prlctl list -i "$name"
id=$(prlctl list -i "$name" | sed -n 's/^ID: //p'); printf '%s\n' "$id" > "$S/private/vm"
mac=$(prlctl list -i "$name" | sed -n 's/^  net0 (+) type=.*mac=\([0-9A-F]*\).*/\1/p'); test "${#mac}" = 12
printf '%s\n' "$mac" > "$S/private/mac"
$R parallels-size prlctl set "$name" --memsize 3072 --cpus 2
ssh-keygen -q -t ed25519 -N '' -C 'R346 clock broker acceptance' -f "$S/private/r346-ssh"
python3 - "$S" "$mac" "$name" <<'PY'
import hashlib, json, sys, re
from pathlib import Path
S, mac, name = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
# The R37 recipe, re-identified: new operator, new host key, new MAC; the mirror and installer fallback that worked on the retry.
y = json.loads((S.parent/'release-r37/ubuntu-installer/retry-official-https/autoinstall.yaml').read_text())
a = y['autoinstall']
a['identity']['hostname'] = 'yofc-clock-r346'; a['identity']['username'] = 'r346ops'
a['ssh']['authorized-keys'] = [(S/'private/r346-ssh.pub').read_text().strip()]
a['early-commands'] = [c.replace('00:1c:42:f0:12:ea', ':'.join(mac[i:i+2].lower() for i in range(0, 12, 2))) for c in a['early-commands']]
a['late-commands'] = [c.replace('90-yofc-r37-acceptance', '90-yofc-r346-acceptance') for c in a['late-commands']]
a['late-commands'] = [c.replace('r37ops', 'r346ops') for c in a['late-commands']]
a['late-commands'] = [c.replace('> /dev/tty2', '> /dev/tty1') for c in a['late-commands']]
assert any('r346ops ALL=(root) NOPASSWD' in c for c in a['late-commands']), a['late-commands']
(S/'ubuntu-installer/autoinstall.yaml').write_text(json.dumps(y, indent=2) + '\n')
(S/'ubuntu-installer/grub.cfg').write_bytes((S.parent/'release-r37/ubuntu-installer/retry-official-https/grub.cfg').read_bytes())
print('autoinstall rendered: host yofc-clock-r346 mac', mac, 'password hash kept from R37 recipe')
PY
shasum -a 256 "$S/../parallels-fixture/media/ubuntu-26.04.1-live-server-arm64.iso" > "$S/evidence/input-iso.sha256"; cat "$S/evidence/input-iso.sha256"
grep -F "$(cut -c1-64 "$S/evidence/input-iso.sha256")" "$S/../parallels-fixture/media/ubuntu-SHA256SUMS" > "$S/evidence/input-iso-pinned.txt" || echo "not in pinned list"

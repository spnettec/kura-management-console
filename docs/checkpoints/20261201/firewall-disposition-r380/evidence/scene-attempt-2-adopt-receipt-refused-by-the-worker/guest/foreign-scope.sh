#!/bin/bash
# R380 guest (Root): the state R374 found, made at will. The v1 publication scope hashes the identity of the
# publication directory together with the Root, so the same complete records in a re-created directory (another
# inode) are a history "written under another Root scope", exactly as the product sees it after a boot whose root
# device number changed (R374: 19 boots of the matrix). The records themselves are copied unchanged; the original
# directory is kept next to it.
set -euo pipefail
base=/var/lib/kura-legacy-firewall
test -d "$base/publication"; test ! -e "$base/publication-before-r380"
test -z "$(find "$base/publication" -name '*.staged' -o -name 'pending*')"
mv "$base/publication" "$base/publication-before-r380"
mkdir -m 700 "$base/publication"
cp -a "$base/publication-before-r380/." "$base/publication/"
chown root:root "$base/publication"; chmod 700 "$base/publication"
sync
echo "records: before $(ls "$base/publication-before-r380" | wc -l), after $(ls "$base/publication" | wc -l); kinds after: $(ls "$base/publication" | sed 's/.*\.//' | sort | uniq -c | awk '{print $2"="$1}' | paste -sd' ')"
echo "directory: mode/owner $(stat -c '%a %U:%G' "$base/publication"); inodes $(stat -c '%i' "$base/publication") now, $(stat -c '%i' "$base/publication-before-r380") before"
cmp <(cd "$base/publication-before-r380" && sha256sum * | sort -k2) <(cd "$base/publication" && sha256sum * | sort -k2) && echo "every record copied byte for byte"

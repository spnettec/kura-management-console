#!/bin/bash
# R380 guest (Root): end the emulated R374 state of foreign-scope.sh: the original publication directory (its
# records untouched) takes its name back; the re-created copy is kept next to it.
set -euo pipefail
base=/var/lib/kura-legacy-firewall
test -d "$base/publication-before-r380"; test -d "$base/publication"; test ! -e "$base/publication-foreign-r380"
mv "$base/publication" "$base/publication-foreign-r380"
mv "$base/publication-before-r380" "$base/publication"
sync
echo "publication directory restored: $(ls "$base/publication" | wc -l) records, inode $(stat -c '%i' "$base/publication"); the foreign copy kept as publication-foreign-r380 with $(ls "$base/publication-foreign-r380" | wc -l) files"

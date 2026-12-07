#!/bin/bash
# R380 guest: one Root disposition through the product's launcher. The reading records the launcher's exit code
# and output; the checkpoint judges them.   $1 status | abandon-restore | complete-restore | adopt-publication
set -uo pipefail
case "$1" in status|abandon-restore|complete-restore|adopt-publication) ;; *) exit 2 ;; esac
out=$(/opt/eclipse/kura/bin/firewall --disposition "$1" 2>&1); rc=$?
printf 'disposition %s -> exit %d\n%s\n' "$1" "$rc" "$(echo "$out" | cut -c1-7000)"
test "$rc" != 127 && test "$rc" != 126

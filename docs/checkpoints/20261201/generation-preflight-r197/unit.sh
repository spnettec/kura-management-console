#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
workspace=$(dirname "$(dirname "$r")")
phase=${1:?phase required}
case "$phase" in
  baseline)
    tests=(test_key_sender_admissions.SenderAdmissionsTest.test_pending_preparation_refuses_a_new_sender_before_intake
        test_key_sender_admissions.SenderAdmissionsTest.test_preparation_gate_is_rechecked_before_an_existing_reservation_enters_intake) ;;
  candidate)
    tests=(test_key_sender_admissions test_key_preparation_history test_key_gwt_sender_namespace test_key_gwt_private_archive) ;;
  *) exit 2 ;;
esac
image=sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643
test "$(docker --context orbstack image inspect -f '{{.Os}}/{{.Architecture}}' "$image")" = linux/arm64
rc=0
docker --context orbstack run --rm --label org.yofc.kura.fixture=r197-core-regression --network none \
    --read-only --tmpfs /tmp:mode=1777 --mount "type=bind,source=$workspace/kura/kura/distrib/src,target=/fixture,readonly" \
    --mount "type=bind,source=$r/private/cipher,target=/cipher,readonly" \
    -w /fixture/test --entrypoint python3 "$image" -B -c '
import sys
import unittest
from types import SimpleNamespace
import test_key_service
test_key_service.CONFIG = SimpleNamespace(java="/usr/bin/java", cipher_jar="/cipher/kura-key-crypto.jar")
unittest.main(module=None, argv=sys.argv)
' "${tests[@]}" > "$r/evidence/unit-$phase.log" 2>&1 || rc=$?
printf 'arm64-unit-%s\t%s\n' "$phase" "$rc" >> "$r/evidence/exit-codes.tsv"
tail -25 "$r/evidence/unit-$phase.log"
exit "$rc"

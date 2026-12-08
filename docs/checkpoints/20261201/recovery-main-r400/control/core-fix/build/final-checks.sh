#!/bin/bash
# R400: package comparison against the release Core and the distrib Python suite before/after, on the final tree.
set -uo pipefail
cd /Users/heyoulin/iot-kura-develop/git
e=.management-restart-20261201/recovery-main-core-r400/evidence
python3 .management-restart-20261201/release-tag-move-r385/control/deb-compare.py .management-restart-20261201/recovery-main-core-r400/artifacts/kura_6.0.0+api2~git20261208144228.1011f51-1_arm64.deb .management-restart-20261201/recovery-input-unit-r396/artifacts/kura_6.0.0+api2~git20261208093437.995be9c-1_arm64.deb "$e/core-deb-compare.txt" > "$e/deb-compare.log" 2>&1
echo "deb-compare rc=$?"
rm -rf /tmp/kura-distrib-release && mkdir -p /tmp/kura-distrib-release && git -C kura archive 995be9ce0b28faa2496b8035b69e47a5eafa9e24 kura/distrib/src | tar -x -C /tmp/kura-distrib-release
run() { docker --context orbstack run --rm --platform linux/arm64 -v "$1:/src:ro" sha256:3e3a89410d6117da4131929d92e4d91e56bb0c13f151ae1dcb120b505c142643 bash -c 'cd /src/test && python3 -B -m unittest discover -p "test_*.py" 2>&1' > "$2" 2>&1; echo "suite rc=$?"; }
run /tmp/kura-distrib-release/kura/distrib/src "$e/distrib-tests-linux-before.log"
git -C kura archive 1011f513076affca99e76d5e56311acc6e722d89 kura/distrib/src > /tmp/kura-distrib-final.tar
mkdir -p /tmp/kura-distrib-final && tar -xf /tmp/kura-distrib-final.tar -C /tmp/kura-distrib-final
run /tmp/kura-distrib-final/kura/distrib/src "$e/distrib-tests-linux-after.log"
python3 - <<'PY'
import re
def bad(path):
    ids = set()
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'^(FAIL|ERROR): (\S+) \((\S+)\)', line)
        if m: ids.add((m.group(1), m.group(2), m.group(3)))
    tail = [l.strip() for l in open(path, encoding='utf-8', errors='replace') if l.startswith(('Ran ', 'FAILED', 'OK'))]
    return ids, tail
e = '.management-restart-20261201/recovery-main-core-r400/evidence/'
a, ta = bad(e + 'distrib-tests-linux-before.log'); b, tb = bad(e + 'distrib-tests-linux-after.log')
print('release Core 995be9ce0b:', ta, len(a)); print('fixed Core 1011f51307 :', tb, len(b))
print('only in fixed:', sorted(b - a)); print('only in release:', sorted(a - b))
PY
rm -rf /tmp/kura-distrib-release /tmp/kura-distrib-final /tmp/kura-distrib-final.tar /tmp/kura-distrib-head-r400
echo "=== final checks done $(date +%H:%M:%S)"

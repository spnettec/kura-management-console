#!/bin/bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")/.." && pwd)
e="$r/evidence"
id=$(cat "$e/id")
test "$(docker inspect -f '{{index .Config.Labels "org.yofc.kura.fixture"}} {{.HostConfig.NetworkMode}} {{json .Mounts}}' "$id")" = 'r192-handoff-capacity none []'
test "$(docker exec "$id" stat -c '%d:%i' /)" = "$(awk '$1=="Root"{print $2}' "$e/scene.log")"
jq -e '.pass and (.choices|length)==32' "$e/browser-fill.json" >/dev/null
snapshot() { docker exec -i "$id" python3 -B - < "$r/control/native-state.py" > "$e/$1.json"; }
snapshot full-native
jq -e '.summedActive==32 and (.handoffs|length)==32 and (.retired|length)==32 and (.operations|length)==2' "$e/full-native.json" >/dev/null
jq -c '.refused.ids' "$e/browser-fill.json" | docker exec -i "$id" python3 -B -c "$(cat "$r/control/refused-original.py")" > "$e/refused-original.json"
printf 'refused-original-fence\t0\n' >> "$e/exit-codes.tsv"
bash "$r/control/run-browser.sh" archive
snapshot archived-native
jq -e '.summedActive==31 and (.handoffs|length)==32 and (.archiveKeys|length)==1' "$e/archived-native.json" >/dev/null
bash "$r/control/run-browser.sh" adopt-local
bash "$r/control/run-browser.sh" readmit
snapshot readmitted-native
python3 - "$e" <<'PY'
import json
from pathlib import Path
import sys

e=Path(sys.argv[1])
def read(name):return json.loads((e/(name+'.json')).read_bytes())
full,archived,after=(read(name) for name in ('full-native','archived-native','readmitted-native'))
archive=read('browser-archive')['archive']
assert read('browser-adopt-local')['archive']==archive
admitted=read('browser-readmit'); ids=admitted['choices'][0]['ids']; following=ids['handoffId']
refused=read('refused-original')['ids']['handoffId']
assert following!=refused and refused not in after['handoffs'] and following not in full['handoffs']
assert after['summedActive']==32 and len(after['handoffs'])==len(after['retired'])==33
assert after['archiveKeys']==archived['archiveKeys']==[['handoffs',archive['operationId']]]
for key in ('handoffs','retired','requests'):
    assert full[key]==archived[key]=={ident:val for ident,val in after[key].items() if ident!=following}
for key in ('root','boot','main','source','operations','leaseInode','agentInvocation'):
    assert full[key]==archived[key]==after[key]
assert admitted['browserHistory']['before']==admitted['browserHistory']['after']==32
PY
printf 'readmitted-original-continuity\t0\n' >> "$e/exit-codes.tsv"
rc=0
docker exec "$id" systemctl restart kura.service > "$e/restart.log" 2>&1 || rc=$?
printf 'restart-main\t%s\n' "$rc" >> "$e/exit-codes.tsv"
test "$rc" = 0
bash "$(dirname "$r")/asset-clone-r187/control/wait-auth.sh" "$id" > "$e/after-restart-auth.txt"
bash "$r/control/run-browser.sh" cold-read
snapshot cold-native
jq -en --slurpfile warm "$e/readmitted-native.json" --slurpfile cold "$e/cold-native.json" '
    ($warm[0].main!=$cold[0].main) and (($warm[0]|del(.main))==($cold[0]|del(.main)))'
printf 'cold-native-continuity\t0\n' >> "$e/exit-codes.tsv"

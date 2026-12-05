"""Call the unchanged Core helper's recovery_input for the handback review with a full traceback (read-only)."""
import grp, json, os, subprocess, sys
from pathlib import Path
base = Path('..')
parent = (base/'operation.id').read_text().strip(); matrix = (base/'matrix-operation.id').read_text().strip()
restore = (base/'restore.id').read_text().strip()
action = sys.argv[1] if len(sys.argv) > 1 else 'review'
token = json.loads((base/'prepare.raw').read_bytes())['result']['confirmationToken']
inner = r'''
import sys, traceback
sys.path.insert(0, '/opt/eclipse/kura/bin')
import kura_key_service as k
try:
    sys.stdout.buffer.write(k.encode(k.recovery_input(%r)) + b'\n')
except Exception:
    traceback.print_exc(); sys.exit(1)
''' % (['nm-handback', action, restore, parent, matrix],)
r = subprocess.run(['/usr/bin/python3', '-I', '-B', '-c', inner], input=json.dumps({'confirmationToken': token}).encode(),
                   capture_output=True, group=grp.getgrnam('kura-management').gr_gid, timeout=120, cwd='/')
print('exit', r.returncode); print(r.stdout.decode()[:300]); print(r.stderr.decode()[-6000:])

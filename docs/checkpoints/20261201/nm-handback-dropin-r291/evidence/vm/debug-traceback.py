"""Run the Core handback publication review with a full traceback of the refusal (debug; helper restored)."""
import grp, json, subprocess
from pathlib import Path
base = Path('..')
parent = (base/'operation.id').read_text().strip(); matrix = (base/'matrix-operation.id').read_text().strip()
restore = (base/'restore.id').read_text().strip()
token = json.loads((base/'prepare.raw').read_bytes())['result']['confirmationToken']
wire = json.dumps({'confirmationToken': token}).encode()
helper = '/opt/eclipse/kura/bin/kura_key_service.py'
orig = Path(helper).read_bytes()
old = b"        except (Failure, OSError, Refused, LifecycleRefused, ValueError, KeyError, subprocess.SubprocessError) as error:\n            print(error.reason if isinstance(error, Failure) else 'RECOVERY_INPUT_REFUSED', file=sys.stderr)\n            sys.exit(1)"
new = b"        except (Failure, OSError, Refused, LifecycleRefused, ValueError, KeyError, subprocess.SubprocessError) as error:\n            import traceback; traceback.print_exc(); print('REFUSED', repr(error), file=sys.stderr)\n            sys.exit(1)"
assert orig.count(old) == 1
Path(helper).write_bytes(orig.replace(old, new))
try:
    r = subprocess.run(['/usr/bin/python3', '-I', '-B', helper, '--recovery-input', 'nm-handback', 'review', restore, parent, matrix],
                       input=wire, capture_output=True, group=grp.getgrnam('kura-management').gr_gid, timeout=120)
    print('exit', r.returncode); print(r.stdout.decode()[:300]); print(r.stderr.decode()[-6000:])
finally:
    Path(helper).write_bytes(orig)
print('restored', Path(helper).read_bytes() == orig)

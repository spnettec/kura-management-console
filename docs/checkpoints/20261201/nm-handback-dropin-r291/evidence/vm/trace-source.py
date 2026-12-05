"""Call the Agent's retired handback source phase under the writer system-change lock and print its refusal (read-only)."""
import fcntl, grp, json, os, subprocess, sys
from pathlib import Path
base = Path('/srv/yofc-r289')
parent = (base/'operation.id').read_text().strip(); matrix = (base/'matrix-operation.id').read_text().strip()
token = json.dumps({'confirmationToken': json.loads((base/'prepare.raw').read_bytes())['result']['confirmationToken']}).encode()
fd = os.open('/var/lib/kura-management-nm-writer/system-change.lock', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
for phase, args in (('retired-handback-source-fd', [matrix, str(fd)]), ('retirement-original', []), ('original', []), ('handback-release-review', [matrix, (base/'restore.id').read_text().strip()])):
    r = subprocess.run(['/usr/bin/yofc-management-agent', 'native-nm-startup', parent, phase, *args], cwd='/',
        env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C'}, group=grp.getgrnam('kura-management').gr_gid, extra_groups=[],
        pass_fds=(fd,), input=token, capture_output=True, timeout=65)
    print(phase, 'exit', r.returncode); print(r.stdout.decode()[:600]); print(r.stderr.decode()[-1500:])

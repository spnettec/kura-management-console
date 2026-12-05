"""Archive only the settled, originally released R229 writer generation."""
import grp
import hashlib
import json
from pathlib import Path
import subprocess

base = Path('/srv/yofc-r292')
root = Path('/var/lib/kura-management-nm-writer')
assert Path.cwd() == base / 'r234'
assert (base / 'root').read_text().strip() == subprocess.check_output(['stat', '-c', '%d:%i', '/'], text=True).strip()
assert (base / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
parent = (base / 'operation.id').read_text().strip()
restore = (base / 'restore.id').read_text().strip()
matrix = (base / 'matrix-operation.id').read_text().strip()
token = json.loads((base / 'prepare.raw').read_bytes())['result']['confirmationToken']
wire = json.dumps({'confirmationToken': token}).encode()
actor = ['/usr/bin/yofc-management-agent', 'native-nm-startup', parent]
expected = 'f070a2e11e5df3e24c622026bc2712acd24e016e857a1127f4337184456b584d'
storage = root / 'nm-owner-history' / parent
slots = ('firewall', 'nm-template', 'nm/nat-confirmed.json', 'nm-ownership')
group = grp.getgrnam('kura-management').gr_gid


def actor_call(phase, label, *extra, expect=0):
    child = subprocess.run([*actor, phase, *extra], input=wire, capture_output=True, group=group, timeout=60)
    print(label, 'exit', child.returncode, flush=True)
    if child.stderr:
        print(child.stderr.decode().strip(), flush=True)
    assert child.returncode == expect
    if child.returncode == 0:
        data = json.loads(child.stdout)
        with Path(f'{label}.json').open('x') as stream:
            json.dump(data, stream, indent=2)
        return data


def images(parent):
    result = {}
    for item in slots:
        path = parent / item
        for entry in [path, *path.rglob('*')]:
            stat = entry.lstat()
            assert not entry.is_symlink()
            checksum = hashlib.sha256(entry.read_bytes()).hexdigest() if entry.is_file() else None
            result[str(entry.relative_to(parent))] = (stat.st_dev, stat.st_ino, stat.st_mode, stat.st_gid, checksum)
    return result


def native():
    return subprocess.check_output(['nft', '-j', '-s', '-a', '-p', 'list', 'ruleset'])


def main():
    return subprocess.check_output(['systemctl', 'show', '-p', 'MainPID', '-p', 'InvocationID', 'kura.service'])


assert not storage.exists()
before = images(root)
netfilter = native()
process = main()
assert b'MainPID=0\n' not in process
actor_call('handback-archive', 'archive-unapproved', '0' * 64, expect=1)
assert before == images(root) and not storage.exists()
released = actor_call('handback-archive', 'archive', expected)
assert released['state'] == 'NM_OWNER_ARCHIVED' and released['releaseReceiptSha256'] == expected
assert all(not (root / slot).exists() for slot in slots)
assert before == images(storage) and main() == process and native() == netfilter
original = actor_call('handback-release-original', 'archived-release-original', matrix, restore)
assert original == json.loads((base / 'release/apply.json').read_bytes())
assert actor_call('handback-archive', 'archived-original-idempotent', expected) == released
assert before == images(storage) and native() == netfilter
print('Archived original writer paths', len(before), 'root', storage, 'no kernel or unit changes')
print('Archive', json.dumps(released, sort_keys=True))

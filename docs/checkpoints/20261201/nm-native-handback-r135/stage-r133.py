"""R133 single-address fixture. Keep the candidate outside Core's startup search path."""
import grp
import hashlib
import ipaddress
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path('/srv/yofc-r133')
WRITER = Path('/var/lib/kura-management-nm-writer')
HISTORY = WRITER / 'nm/history'
HANDOVER = 'bb32c2de-d4fb-4cf6-8bc0-1d5b34fce233'
MATRIX = 'cd2c5ad6-1295-48c8-81b6-9e6d982e567c'
SNAPSHOT = '1c1272ca5a5e6c19fcd37cd917092bf3e077ca8e421b1dc63901540b054295c6'
COMMITTED = 'b73ccba5b9d4e868c2aedc621a9ea79f3aa2c811c5db6cf6c796047782372e8e'
PID = 'org.eclipse.kura.net.admin.NetworkConfigurationService'
LAN = 'enp0s6'
PROFILE = '4e06577f-2357-496d-98ab-6c75dcfa9dfa'
JAR = Path('/opt/eclipse/kura/libexec/key-recovery/kura-offline-recovery.jar')
NS = '{http://eurotech.com/esf/2.0}'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def one(items):
    item, = items
    return item


def run(*args):
    return subprocess.check_output(args, text=True, timeout=45).strip()


def matrix(suffix):
    return (HISTORY / f'{MATRIX}.{suffix}.json').read_bytes()


def current_snapshot():
    return max(Path('/opt/eclipse/kura/user/snapshots').glob('snapshot_*.xml'),
               key=lambda p: int(p.stem.split('_')[1]))


def read_originals():
    assert (BASE / 'operation.id').read_text().strip() == HANDOVER
    assert (BASE / 'matrix-operation.id').read_text().strip() == MATRIX
    assert (WRITER.stat().st_dev, WRITER.stat().st_ino) == (2050, 2883592)
    token = json.loads((BASE / 'prepare.raw').read_bytes())['result']['confirmationToken']
    result = subprocess.run(['/usr/bin/yofc-management-agent', 'native-nm-startup', HANDOVER,
                             'retired-inverse-original'], group=grp.getgrnam('kura-management').gr_gid,
                            capture_output=True, input=json.dumps({'confirmationToken': token}).encode(),
                            check=True, timeout=40)
    original = json.loads(result.stdout)
    current_file = WRITER / 'firewall' / f'retired-inverse-{sys.argv[1]}-receipt.json'
    current = json.loads(current_file.read_bytes())
    assert current['physicalEpoch']['bootId'] == sys.argv[1]
    for k in ['operationId', 'state', 'reviewSha256', 'readback']:
        assert original[k] == current[k]
    assert current['operationId'] == HANDOVER and current['state'] == 'RETIRED_INVERSE_APPLIED'

    journal = json.loads(matrix('journal'))
    intent = json.loads(matrix('intent'))
    receipt = json.loads(matrix('receipt'))
    assert all(v['operationId'] == MATRIX for v in (journal, intent, receipt))
    assert journal['terminalReceiptSha256'] == COMMITTED == sha(matrix('receipt'))
    assert journal['state'] == receipt['state'] == 'COMMITTED'
    assert journal['intentSha256'] == receipt['intentSha256'] == sha(matrix('intent'))
    assert intent['candidateDigest'] == receipt['candidateDigest'] == journal['candidateDigest']
    lease = WRITER / 'nm-ownership' / f'{HANDOVER}.lease.json'
    assert intent['delegationBinding'] == journal['delegationBinding']
    assert intent['delegationBinding']['operationId'] == HANDOVER
    assert intent['delegationBinding']['leaseSha256'] == sha(lease.read_bytes())
    action = one(x for x in journal['actionIntents'] if x['action'] == 'profile')
    assert action['sha256'] == sha(matrix('profile.intent'))
    profiles = json.loads(matrix('profile.intent'))
    assert profiles['operationId'] == MATRIX
    row = one(profiles['profiles'])
    assert row['interface'] == LAN and row['uuid'] == PROFILE
    return row, current_file


def address(settings):
    group = settings['ipv4']
    assert group['method'] == {'type': 's', 'data': 'manual'}
    assert group['address-data']['type'] == 'aa{sv}'
    entry = one(group['address-data']['data'])
    assert entry['address']['type'] == 's' and entry['prefix']['type'] == 'u'
    return ipaddress.IPv4Interface((entry['address']['data'], entry['prefix']['data']))


def semantic_delta(before, after):
    old, new = address(before), address(after)
    assert old.network == new.network and old.ip != new.ip
    assert before.keys() == after.keys()
    for group in before:
        if group != 'ipv4':
            assert before[group] == after[group]
            continue
        a, b = before[group].copy(), after[group].copy()
        # The original legacy addresses representation carries the same address/prefix and no gateway.
        legacy = one(a.pop('addresses')['data'])
        assert legacy == [int.from_bytes(old.ip.packed, sys.byteorder), old.network.prefixlen, 0]
        for fields in (a, b):
            fields.pop('address-data')
            assert fields.pop('dns', {'type': 'au', 'data': []}) == {'type': 'au', 'data': []}
        assert a == b
    return old, new


def active_state():
    assert run('systemctl', 'show', '-P', 'MainPID', 'kura.service') == '0'
    assert run('systemctl', 'is-active', 'NetworkManager', 'kura-management-agent-v2') == 'active\nactive'
    assert run('nmcli', '-g', 'GENERAL.CON-UUID', 'dev', 'show', LAN) == PROFILE
    return (run('nmcli', '-g', 'ipv4.addresses', 'connection', 'show', PROFILE),
            run('nmcli', '-g', 'IP4.ADDRESS', 'device', 'show', LAN))


def validate(path):
    assert sha(JAR.read_bytes()) == '99f647964fbbb44e32b098bab1e1b2a7e0a3719958bac4cdd322a34456066487'
    result = json.loads(run('/usr/bin/java', '-Xmx160m', '-jar', str(JAR), 'validate',
                            '--input', str(path), '--mode', 'plain', '--key-file',
                            '/etc/kura/credentials/kura_encryption_key', '--password-policy', 'logical-v1'))
    assert result['artifactSha256'] == sha(path.read_bytes()) and result['passwordEncoding'] == 'BASE64_LOGICAL_V1'
    return result


def project(raw, old, new):
    root = ET.fromstring(raw)
    assert root.get('passwordEncoding') == 'BASE64_LOGICAL_V1'
    config = one(cfg for cfg in root.findall(NS + 'configuration') if cfg.get('pid') == PID)
    props = one(config.findall(NS + 'properties'))

    def value(suffix):
        prop = one(p for p in props if p.get('name') == f'net.interface.{LAN}.config.ip4.{suffix}')
        assert prop.get('array') == 'false' and prop.get('encrypted') == 'false'
        return one(prop.findall(NS + 'value'))

    assert value('prefix').text == str(old.network.prefixlen)
    element = value('address')
    assert element.text == str(old.ip)
    element.text = str(new.ip)
    # Restrict the byte edit to the selected unique scalar and compare the entire parsed document afterwards.
    name = re.escape(f'net.interface.{LAN}.config.ip4.address'.encode())
    pattern = rb'(<esf:property\b[^>]*\bname="' + name + rb'"[^>]*>\s*<esf:value>)' + re.escape(str(old.ip).encode()) + rb'(</esf:value>)'
    candidate, edits = re.subn(pattern, lambda m: m[1] + str(new.ip).encode() + m[2], raw)
    assert edits == 1 and ET.tostring(ET.fromstring(candidate)) == ET.tostring(root)
    return candidate


def binding(path):
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode)
    return (st.st_dev, st.st_ino, sha(path.read_bytes()))


def main():
    assert sys.flags.optimize == 0 and os.getuid() == 0
    assert run('hostname') == 'yofc-nm-native-interruption-r133-20261202'
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip() == sys.argv[1]
    row, current_receipt = read_originals()
    old, new = semantic_delta(row['sourceSettings'], row['settings'])
    assert (old, new) == semantic_delta(row['sourceApplied'], row['applied'])
    assert active_state() == (str(new), str(new))
    path = current_snapshot()
    startup = WRITER / 'nm-ownership' / f'{HANDOVER}.startup-files-intent.json'
    files = [path, current_receipt, startup, Path('/etc/kura/network-owner-agent')]
    for step in json.loads(startup.read_bytes())['steps']:
        file = Path(step['path'])
        assert binding(file)[2] == step['sha256']
        files.append(file)
    original = [binding(p) for p in files]
    assert original[0][2] == SNAPSHOT
    raw = path.read_bytes()
    before = validate(path)
    candidate = project(raw, old, new)
    folder = BASE / 'r135-candidate'
    folder.mkdir(mode=0o700, exist_ok=True)
    assert folder.is_dir() and not folder.is_symlink() and (folder.stat().st_uid, stat.S_IMODE(folder.stat().st_mode)) == (0, 0o700)
    target = folder / (sha(candidate) + '.xml')
    try:
        fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
    except FileExistsError:
        assert not target.is_symlink() and target.lstat().st_nlink == 1 and target.read_bytes() == candidate
    else:
        with os.fdopen(fd, 'wb') as out:
            out.write(candidate)
            out.flush()
            os.fsync(out.fileno())
        fd = os.open(folder, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    after = validate(target)
    assert {k:v for k,v in before.items() if k != 'artifactSha256'} == {k:v for k,v in after.items() if k != 'artifactSha256'}
    assert [binding(p) for p in files] == original and current_snapshot() == path
    assert active_state() == (str(new), str(new)) and read_originals()[0] == row
    print(json.dumps({'boot': sys.argv[1], 'handover': HANDOVER, 'matrix': MATRIX, 'matrixReceiptSha256': COMMITTED,
                      'uuid': PROFILE, 'sourceAddress': str(old), 'candidateAddress': str(new), 'profileAndDeviceAddress': str(new),
                      'source': before, 'candidate': after, 'candidateInode': target.stat().st_ino,
                      'equalLength': len(raw) == len(candidate), 'changedBytes': sum(a != b for a,b in zip(raw,candidate)),
                      'unchangedOriginalFiles': len(files), 'installedSnapshot': path.name, 'coreMainPID': 0}, sort_keys=True))


if __name__ == '__main__':
    main()

"""Approve only the exact stopped NAT source returned by the installed Agent."""
import grp
import json
from pathlib import Path
import re
import socket
import struct
import subprocess
import uuid


assert Path.cwd() == Path('/srv/yofc-r297/r230')
base = Path('..')
writer = Path('/var/lib/kura-management-nm-writer')
assert (base / 'root').read_text().strip() == subprocess.check_output(['stat','-c','%d:%i','/'],text=True).strip()
assert (base / 'boot.id').read_bytes() == Path('/proc/sys/kernel/random/boot_id').read_bytes()
assert subprocess.check_output(['systemctl','show','-P','MainPID','kura.service'],text=True).strip() == '0'
parent = (base / 'operation.id').read_text().strip()
matrix = (base / 'matrix-operation.id').read_text().strip()
token = json.loads((base / 'prepare.raw').read_bytes())['result']['confirmationToken']
assert re.fullmatch('[0-9a-f]{32}', token)
agent = ['/usr/bin/yofc-management-agent', 'native-nm-startup', parent]


def live_generation():
    with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 12) as sock:
        sock.bind((0, 0))
        sock.settimeout(3)
        sock.sendto(struct.pack('=IHHII', 20, (10 << 8) | 16, 1, 1, sock.getsockname()[0]) + bytes(4), (0, 0))
        packet = sock.recv(4096)
    length, kind, _, seq, _ = struct.unpack_from('=IHHII', packet)
    assert kind == (10 << 8) | 15 and seq == 1
    offset = 20
    while offset < length:
        size, attribute = struct.unpack_from('=HH', packet, offset)
        assert size >= 4 and offset + size <= length
        if attribute & 0x3fff == 1:
            assert size == 8
            return struct.unpack_from('>I', packet, offset + 4)[0]
        offset += (size + 3) & ~3
    raise ValueError('Missing live nftables generation')


def invoke(phase, label, *args, review=None, success=True, nat=True):
    # Phases without a stopped-NAT review accept an approval of at most 1024 bytes (R291 fixture lesson).
    approval = {'confirmationToken':token}
    if review is not None and nat:
        approval['stoppedNatReview'] = review
    result = subprocess.run([*agent, phase, *args], input=json.dumps(approval).encode(), capture_output=True,
                            group=grp.getgrnam('kura-management').gr_gid, timeout=95)
    with Path(f'{label}.raw').open('xb') as output:
        output.write(result.stdout)
    print(label,'exit',result.returncode,flush=True)
    if result.returncode:
        print(result.stderr.decode().strip(),flush=True)
        assert not success
        return result.stderr.decode()
    assert success
    response=json.loads(result.stdout)
    print({key:response[key] for key in ('state','operationId','nmOperationId','revision','sourceDigest','nmReceiptSha256',
           'kernelEffect','dispatchEnabled','ownerGrant','historical','nativePlan') if key in response},flush=True)
    return response


before = live_generation()
initial = json.loads((writer / 'firewall/imported-confirmed.json').read_bytes())['kernel']['kernelGeneration']
# The same-boot fixture expects exactly one generation since the import. The
# generation counter is per boot: after a real Linux boot compare with this boot's
# firewall boot restore read-back instead of the takeover boot's import record.
boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
restored = json.loads((writer / f'firewall/boot-restore/{boot}.receipt.json').read_bytes())['nativeReadback']['kernelGeneration']
assert restored <= before
print('Import generation (takeover boot)', initial, 'boot-restore read-back', restored, 'current', before, flush=True)
assert 'CONFLICT' in invoke('stopped-nat-review','wrong-nm-id',str(uuid.uuid4()),success=False)
review = invoke('stopped-nat-review','stopped-nat-review',matrix)
assert review['state']=='STOPPED_NAT_SOURCE_REVIEWED' and review['nmOperationId']==matrix
assert review['ownerGrant'] is False and review['kernelEffect'] is False
changed = review | {'cohortDigest': '0'*64}
assert 'approved stopped automatic NAT review changed' in invoke('stopped-nat-apply','reject-changed-review',matrix,review=changed,success=False)
assert not (writer / 'firewall/transaction.json').exists()
assert live_generation()==before
outcome=invoke('stopped-nat-apply','stopped-nat-apply',matrix,review=review)
assert outcome['state']=='OBSERVED' and outcome['kernelEffect'] is False and outcome['dispatchEnabled'] is False
original=invoke('stopped-nat-original','stopped-nat-original',matrix,review=review)
assert original['state']=='OBSERVED' and original['historical'] is True
assert invoke('stopped-source','stopped-source-after',nat=False)['state']=='STOPPED_SOURCE_VERIFIED'
assert live_generation()==before
print('Native generation unchanged by metadata settlement',before)

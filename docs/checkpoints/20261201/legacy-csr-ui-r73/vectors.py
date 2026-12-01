import hashlib,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,'/usr/lib/kura-management-console')
from agent_control import AgentControl,Setup
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    marker=root/'usr/share/kura-management-agent/package-v1'
    marker.parent.mkdir(parents=True)
    marker.write_bytes(b'kura-management-agent-v1\n')
    marker.chmod(0o644)
    d=root/'var/lib/kura-management-agent/certificate-requests'
    d.mkdir(parents=True)
    csr=d/'request.csr'
    record=d/'pending.json'
    original=Path('/var/tmp/r73/input.csr').read_bytes()
    data=json.loads(Path('/var/tmp/r73/input-record.json').read_bytes())
    control=AgentControl(Setup(root))
    for case in ('ok','different-key','different-gateway','extra-pem','writable','wrong-signature'):
        csr.write_bytes(original)
        csr.chmod(0o600)
        values=data.copy()
        if case=='different-key':values['publicKeySha256']='0'*64
        if case=='different-gateway':values['gatewayId']='other'
        if case=='extra-pem':csr.write_bytes(original+original)
        if case=='writable':csr.chmod(0o666)
        if case=='wrong-signature':
            import base64
            lines=original.splitlines();der=bytearray(base64.b64decode(b''.join(lines[1:-1])))
            der[-1]^=1
            import textwrap
            csr.write_bytes(b'\n'.join([lines[0],*[s.encode() for s in textwrap.wrap(base64.b64encode(der).decode(),64)],lines[-1],b'']))
        record.write_text(json.dumps(values));record.chmod(0o600)
        try: result=control.legacy_csr()
        except (RuntimeError, __import__('subprocess').CalledProcessError):
            assert case!='ok'
            print(case,'refused')
        else:
            assert case=='ok' and result['csrSha256']==hashlib.sha256(original).hexdigest()
            print(case,'verified')

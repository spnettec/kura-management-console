import hashlib
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import signal
import ssl
import subprocess
import sys
import tarfile
import uuid

os.umask(0o077)
action, name = sys.argv[1:]
base = Path(os.environ.get('MATRIX_ROOT','/r79'))
module_path = Path(os.environ.get('MATRIX_RELEASE','/r79/release'))/'usr/lib/kura-management-agent/setup.py'
spec = importlib.util.spec_from_file_location('agent_setup', module_path)
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)
site = base/'cases'/name
root = site/'root'
control = agent.Setup(root)
config = root/agent.CONFIG.lstrip('/')
bundle = config/'legacy-identity.tar'
public = base/'public'
slot = site/'backend'/(site/'request-id').read_text().strip()
gateway = base.name+'-'+name
der_hash = lambda pem: hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest()

if action == 'prepare':
    root.mkdir(mode=0o700)
    control.init_local()
    control.path('/etc/machine-id').write_text(uuid.uuid4().hex)
    control.path(agent.STATE).mkdir(parents=True)
    parts = {'ca.pem':(public/'issuer.pem').read_bytes(), 'agent.pem':(public/(name+'.pem')).read_bytes(),
             'agent.key':subprocess.check_output(['openssl','pkey','-inform','DER','-in',slot/'private.pk8'])}
    parts['manifest.json'] = json.dumps(dict(schemaVersion=1, purpose='identity', gatewayId=gateway,
        endpoint='https://localhost:22879', caFingerprint=der_hash(parts['ca.pem']),
        certificateFingerprint=der_hash(parts['agent.pem']))).encode()
    with tarfile.open(bundle,'x',format=tarfile.USTAR_FORMAT) as out:
        for key,value in parts.items():
            entry = tarfile.TarInfo(key)
            entry.size = len(value)
            out.addfile(entry,io.BytesIO(value))
    (site/'original.env').write_bytes((config/'agent.env').read_bytes())
elif action == 'cut':
    leaves = {'marker':'.identity-installing','backup':'local-enrollment-before.env',
              'ca':'ca.pem','leaf':'agent.pem','key':'agent.key'}
    code, first = inspect.getsourcelines(agent.Setup.replace_bytes)
    line = first + next(i for i,s in enumerate(code) if s.strip()=='out.write(value)')
    def trace(frame,event,arg):
        if frame.f_code.co_filename != str(module_path):
            return trace
        func = frame.f_code.co_name
        kill = ((event=='return' and func=='put_durable' and name in leaves and frame.f_locals['path']==config/leaves[name])
                or (event=='return' and name=='env' and func=='replace_bytes')
                or (event=='return' and name=='receipt' and func=='publish_local_import')
                or (event=='line' and name=='partial' and func=='replace_bytes' and frame.f_lineno==line))
        if kill:
            os.kill(os.getpid(),signal.SIGKILL)
        return trace
    def audit(event,args):
        if name=='envtemp' and event=='os.rename' and args[0]==str(config/'.agent.env.transfer-new'):
            os.kill(os.getpid(),signal.SIGKILL)
    sys.addaudithook(audit)
    sys.settrace(trace)
    control.local_identity_bundle(hashlib.sha256(bundle.read_bytes()).hexdigest())
    raise AssertionError('interruption point missed')
elif action == 'finish':
    record,pending = control.local_import_record()
    assert pending == (name!='receipt')
    def snapshot():
        return {p.name:(p.stat().st_ino,hashlib.sha256(p.read_bytes()).digest())
                for p in config.iterdir() if p.is_file()}
    before = snapshot()
    try:
        control.finish_local_import(str(uuid.uuid4()))
        raise AssertionError('unrelated operation accepted')
    except RuntimeError as error:
        assert 'Original import operation' in str(error)
    assert before == snapshot()
    try:
        result = control.finish_local_import(record['operationId'])
    except RuntimeError as error:
        assert snapshot()==before
        print(json.dumps(dict(case=name,operation=record['operationId'],state='PRESERVED',reason=str(error))))
        sys.exit(3)
    assert control.check()['AGENT_GATEWAY_ID']==gateway
    assert control.check()['AGENT_REMOTE_ENABLED']=='0'
    assert (config/'local-enrollment-before.env').read_bytes()==(site/'original.env').read_bytes()
    assert (config/'agent.pem').read_bytes()==(public/(name+'.pem')).read_bytes()
    assert (config/'ca.pem').read_bytes()==(public/'issuer.pem').read_bytes()
    assert (config/'agent.key').read_bytes()==subprocess.check_output(['openssl','pkey','-inform','DER','-in',slot/'private.pk8'])
    completed = snapshot()
    assert control.finish_local_import(record['operationId'])==result
    assert completed==snapshot()
    print(json.dumps(dict(case=name,operation=record['operationId'],state=result['state'],fingerprint=record['fingerprint'])))

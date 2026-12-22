#!/usr/bin/python3
"""Fixed host-admin delegation to the separately paired native agent controller.

No service mutation, arbitrary path, environment editing, key access or channel
activation is exposed. The agent owns the durable original grant and recovery.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import uuid
from urllib.parse import urlsplit
from setup import Setup

PROGRAM='/usr/lib/kura-management-agent/yofc-agent-admin'
SHARE='/usr/share/kura-management-agent/'
FILES={PROGRAM:None,
       **{'/usr/lib/systemd/system/'+name:name for name in [
           'kura-management-agent-v2.service','kura-management-agent-enrollment.socket',
           'kura-management-agent-enrollment@.service','kura-management-enrollment-reader.socket',
           'kura-management-enrollment-reader@.service']}}
UNITS=('kura.service','kura-management-agent-v2.service','kura-management-agent-enrollment.socket',
       'kura-management-enrollment-reader.socket','kura-management-agent.service')
ENV={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C'}


class AgentControl:
    def __init__(self,setup=None):self.setup=setup or Setup()

    @staticmethod
    def identity(value):
        if not isinstance(value,str) or str(uuid.UUID(value))!=value or not uuid.UUID(value).int:
            raise RuntimeError('Canonical original native identity required')
        return value

    @staticmethod
    def decode(raw):
        def unique(pairs):
            value={}
            for key,item in pairs:
                if key in value:raise RuntimeError('Duplicate native control property')
                value[key]=item
            return value
        return json.loads(raw,object_pairs_hook=unique)

    def protected(self,name, *, modes=(0o644,), limit=2*1024*1024):
        path=self.setup.path(name)
        for parent in path.parents:
            info=parent.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
                raise RuntimeError('Native control requires Root-protected parents')
            if parent==self.setup.root:break
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOATIME)
        with os.fdopen(fd,'rb') as stream:
            info=os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_gid!=0
                    or stat.S_IMODE(info.st_mode) not in modes or info.st_nlink!=1 or info.st_size>limit):
                raise RuntimeError('Native control requires Root-owned packaged files')
            raw=stream.read(limit+1);after=os.fstat(stream.fileno())
            stable=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_uid,x.st_gid,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
            if len(raw)>limit or stable(info)!=stable(after) or stable(info)!=stable(path.lstat()):
                raise RuntimeError('Native control payload changed during inspection')
            return raw

    def legacy_csr(self):
        if self.protected(SHARE+'package-v1') != b'kura-management-agent-v1\n':
            raise RuntimeError('Legacy gateway package required')
        directory = '/var/lib/kura-management-agent/certificate-requests/'
        record = self.decode(self.protected(directory+'pending.json', modes=(0o600,), limit=4096))
        if (not isinstance(record, dict) or record.get('schema') != 'yofc.agent.certificate-request.v1'
                or not isinstance(record.get('gatewayId'), str)
                or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', record['gatewayId'])):
            raise RuntimeError('Invalid original CSR record')
        pem = self.protected(directory+'request.csr', modes=(0o600,0o644), limit=16384)
        def openssl(*args):
            return subprocess.run(['/usr/bin/openssl','req',*args],input=pem,capture_output=True,
                                  env=ENV,check=True,timeout=5)
        verified = openssl('-verify','-noout')
        messages = (verified.stdout + verified.stderr).splitlines()
        subject = openssl('-noout','-subject','-nameopt','RFC2253').stdout.decode().strip()
        if (b'Certificate request self-signature verify OK' not in messages
                or subject.removeprefix('subject=').strip() != 'CN='+record['gatewayId']
                or openssl('-outform','PEM').stdout != pem):
            raise RuntimeError('Original public CSR verification failed')
        public_key = openssl('-pubkey','-noout').stdout
        if hashlib.sha256(public_key).hexdigest() != record.get('publicKeySha256'):
            raise RuntimeError('Original CSR public key differs')
        return {'gatewayId':record['gatewayId'],'csrPem':pem.decode('ascii'),
                'csrSha256':hashlib.sha256(pem).hexdigest()}

    def installed_legacy_certificate(self):
        if self.protected(SHARE+'package-v1') != b'kura-management-agent-v1\n':
            raise RuntimeError('Legacy gateway package required')
        config = '/etc/kura-management-agent/'
        if any(os.path.lexists(self.setup.path(config+flag)) for flag in ('.identity-installing','.identity-transferring')):
            raise RuntimeError('Original identity maintenance is incomplete')
        raw = self.protected(config+'agent.env',modes=(0o600,),limit=65536)
        fields = {}
        for line in raw.decode().splitlines():
            key, _, value = line.partition('=')
            if key in ('AGENT_GATEWAY_ID','AGENT_CONSOLE_ENDPOINT','AGENT_BINDING_GENERATION'):
                if key in fields:raise RuntimeError('Ambiguous installed identity')
                fields[key] = value
        gateway = fields.get('AGENT_GATEWAY_ID','')
        endpoint = fields.get('AGENT_CONSOLE_ENDPOINT','')
        generation = fields.get('AGENT_BINDING_GENERATION','')
        if (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',gateway)
                or not re.fullmatch(r'https://[A-Za-z0-9.:\[\]-]+/?',endpoint)
                or not re.fullmatch(r'[1-9][0-9]{0,17}',generation)):
            raise RuntimeError('Installed legacy binding required')
        cert = self.protected(config+'agent.pem',modes=(0o600,),limit=65536)
        der = subprocess.run(['/usr/bin/openssl','x509','-outform','DER'],input=cert,env=ENV,
                             capture_output=True,check=True,timeout=5).stdout
        if raw != self.protected(config+'agent.env',modes=(0o600,),limit=65536):
            raise RuntimeError('Installed legacy binding changed during observation')
        return {'gatewayId':gateway,'endpoint':endpoint,'bindingGeneration':generation,
                'fingerprint':hashlib.sha256(der).hexdigest()}

    def local_identity_bundle(self, expected_digest=None):
        if self.protected(SHARE+'package-v1') != b'kura-management-agent-v1\n':
            raise RuntimeError('Legacy gateway package required')
        command = ['/usr/sbin/kura-agent-setup']
        if expected_digest is None:
            command.append('review-local-bundle')
        else:
            if not isinstance(expected_digest, str) or not re.fullmatch('[0-9a-f]{64}', expected_digest):
                raise RuntimeError('Reviewed bundle digest required')
            command.extend(['import-local-bundle','--expected-sha256',expected_digest])
        result = subprocess.run(command, env=ENV, capture_output=True, check=True, timeout=30)
        value = self.decode(result.stdout)
        if expected_digest is not None:
            installed = self.installed_legacy_certificate()
            if value['bundleSha256'] != expected_digest or any(
                    value[field] != installed[field] for field in ('gatewayId','endpoint','fingerprint')):
                raise RuntimeError('Installed legacy identity differs from the reviewed bundle')
        return {field:value[field] for field in ('gatewayId','endpoint','fingerprint','caFingerprint','bundleSha256')}

    def recover_local_import(self, operation=None):
        if self.protected(SHARE+'package-v1') != b'kura-management-agent-v1\n':
            raise RuntimeError('Legacy gateway package required')
        def invoke(*args):
            return self.decode(subprocess.run(['/usr/sbin/kura-agent-setup',*args], env=ENV,
                                              capture_output=True, check=True, timeout=30).stdout)
        record = invoke('inspect-local-import')
        if operation is None:
            return record
        if self.identity(operation) != record['operationId']:
            raise RuntimeError('Original import operation required')
        result = invoke('finish-local-import', '--operation', operation)
        if result != {'operationId':operation, 'state':'COMPLETE'}:
            raise RuntimeError('Unverified local import result')
        installed = self.installed_legacy_certificate()
        if any(installed[field] != record[field] for field in ('gatewayId','endpoint','fingerprint')):
            raise RuntimeError('Installed legacy identity differs from recovered import')
        return {**record, 'state':'COMPLETE'}

    def signed_legacy_certificate(self, request, *, apply):
        if not isinstance(request, dict) or set(request) != {'csrSha256','endpoint','caPem','certPem'}:
            raise RuntimeError('Expected original CSR and public certificate pair')
        original = self.legacy_csr()
        if request['csrSha256'] != original['csrSha256']:
            raise RuntimeError('Original request changed')
        endpoint = request['endpoint']
        if not isinstance(endpoint,str) or len(endpoint)>2048 or not re.fullmatch(r'https://[A-Za-z0-9.:\[\]-]+/?',endpoint):
            raise RuntimeError('HTTPS endpoint required')
        parsed_endpoint = urlsplit(endpoint)
        if not parsed_endpoint.hostname or parsed_endpoint.port == 0:
            raise RuntimeError('Valid HTTPS endpoint required')
        with tempfile.TemporaryDirectory(prefix='kura-legacy-public-') as temp:
            files = {}
            for name in ('caPem','certPem'):
                text = request[name]
                if not isinstance(text,str) or len(text)>65536:
                    raise RuntimeError('Public certificate required')
                raw = text.replace('\r\n','\n').strip().encode('ascii') + b'\n'
                parsed = subprocess.run(['/usr/bin/openssl','x509','-outform','PEM'],input=raw,
                                        env=ENV,capture_output=True,check=True,timeout=5)
                if parsed.stdout != raw:
                    raise RuntimeError('One public PEM certificate per file required')
                files[name] = Path(temp)/name
                files[name].write_bytes(raw)
            def run(*args, data=None):
                return subprocess.run(args,input=data,env=ENV,capture_output=True,check=True,timeout=15).stdout
            run('/usr/bin/openssl','verify','-purpose','sslclient','-CAfile',files['caPem'],files['certPem'])
            key = run('/usr/bin/openssl','x509','-in',files['certPem'],'-pubkey','-noout')
            if key != run('/usr/bin/openssl','req','-pubkey','-noout',data=original['csrPem'].encode()):
                raise RuntimeError('Signed certificate differs from original CSR')
            fingerprint = hashlib.sha256(run('/usr/bin/openssl','x509','-in',files['certPem'],'-outform','DER')).hexdigest()
            ca_fingerprint = hashlib.sha256(run('/usr/bin/openssl','x509','-in',files['caPem'],'-outform','DER')).hexdigest()
            material = [original['csrSha256'], endpoint, ca_fingerprint, fingerprint]
            material_sha = hashlib.sha256(json.dumps(material,separators=(',',':')).encode()).hexdigest()
            if apply:
                if self.setup.root != Path('/'):
                    raise RuntimeError('Installed gateway required')
                run('/usr/sbin/kura-agent-setup','activate-pending-certificate','--expected-csr-sha256',
                    original['csrSha256'],'--expected-material-sha256',material_sha,
                    '--endpoint',endpoint,'--ca',files['caPem'],'--cert',files['certPem'])
                installed = self.protected('/etc/kura-management-agent/agent.pem',modes=(0o600,),limit=65536)
                if installed != files['certPem'].read_bytes():
                    raise RuntimeError('Installed certificate readback differs')
            return {'gatewayId':original['gatewayId'],'csrSha256':original['csrSha256'],
                    'fingerprint':fingerprint,'endpoint':endpoint,'caFingerprint':ca_fingerprint,
                    'bundleSha256':material_sha}

    def admin_digest(self,profile):
        # The administrator is a built artifact. The standalone dpkg hook
        # binds its ELF image to this package's source and installation role.
        image=self.protected(PROGRAM,modes=(0o755,),limit=48*1024*1024)
        control=self.protected('/var/lib/dpkg/info/kura-management-agent.postinst',
                               modes=(0o755,),limit=48*1024*1024)
        magic=b'YOFC-DEB-HOOK-v1\n'
        if (not image.startswith(b'\x7fELF') or not control.startswith(image)
                or not control.endswith(magic)):
            raise RuntimeError('Native code differs from its Root source pair')
        trailer=control[len(image):-len(magic)]
        if not 4<len(trailer)<=4100 or int.from_bytes(trailer[-4:],'big')!=len(trailer)-4:
            raise RuntimeError('Invalid native package binding')
        record=self.decode(trailer[:-4])
        digest=hashlib.sha256(image).hexdigest()
        if (record.get('schemaVersion')!=1 or record.get('script')!='postinst'
                or record.get('profile')!=profile or record.get('adminSha256')!=digest):
            raise RuntimeError('Invalid native package binding')
        return digest,record['pair']

    def verify(self):
        if self.protected(SHARE+'package-v2')!=b'kura-management-agent-v2\n':
            raise RuntimeError('A separately installed native agent is required')
        meta=self.decode(self.protected(SHARE+'native-profile.json'))
        source_raw=self.protected(SHARE+'source-manifest.json')
        source=self.decode(source_raw)
        if (not isinstance(meta,dict) or set(meta)!={'schemaVersion','profile','files'}
                or type(meta['schemaVersion']) is not int or meta['schemaVersion']!=1
                or meta['profile']!='native-nonroot-v1' or not isinstance(meta['files'],dict)
                or set(meta['files'])!=set(FILES) or not isinstance(source,dict)
                or type(source.get('schemaVersion')) is not int or source['schemaVersion']!=2):
            raise RuntimeError('Exact installed native source pair required')
        rows=source.get('sourceFiles')
        if not isinstance(rows,list) or not 1<=len(rows)<=4096:raise RuntimeError('Native source pins required')
        pins={row['path']:row['sha256'] for row in rows}
        if len(pins)!=len(rows):raise RuntimeError('Duplicate native source pin')
        executable,pair=self.admin_digest(meta['profile'])
        if (pair.get('sourceManifestSha256')!=hashlib.sha256(source_raw).hexdigest()
                or pair.get('unitSha256')!=meta['files']['/usr/lib/systemd/system/kura-management-agent-v2.service']
                or not re.fullmatch('[a-f0-9]{64}',pins.get('src/bin/yofc-agent-admin.rs',''))):
            raise RuntimeError('Native code differs from its Root source pair')
        for name,relative in FILES.items():
            expected=meta['files'][name]
            if (not isinstance(expected,str) or not re.fullmatch('[a-f0-9]{64}',expected)
                    or (name==PROGRAM and executable!=expected)
                    or (name!=PROGRAM and (hashlib.sha256(self.protected(name)).hexdigest()!=expected
                        or expected!=pins.get('packaging/'+relative)))):
                raise RuntimeError('Native code differs from its Root source pair')

    def invoke(self,action,*args):
        self.verify()
        if self.setup.root!=Path('/'):
            raise RuntimeError('Native actions require the installed host controller')
        result=subprocess.run([PROGRAM,'native',action,*args],env=ENV,
                              capture_output=True,text=True,timeout=45)
        if result.returncode or len(result.stdout)>65536:
            raise RuntimeError('Native operation is unverified; retain its original ID and observe')
        return self.decode(result.stdout)

    def inspect(self):
        value=self.invoke('inspect')
        fields={'schemaVersion','profile','initializationId','sourceManifestSha256','nativeUid','controlGid',
                'permission','requestId','readiness'}
        if (not isinstance(value,dict) or set(value)!=fields or type(value['schemaVersion']) is not int
                or value['schemaVersion']!=1 or value['profile']!='native-nonroot-v1'
                or not isinstance(value['sourceManifestSha256'],str)
                or not re.fullmatch('[a-f0-9]{64}',value['sourceManifestSha256'])
                or any(type(value[key]) is not int or not 0<value[key]<4294967295 for key in ['nativeUid','controlGid'])
                or value['permission'] not in ['NONE','PENDING','GRANTED'] or value['readiness'] not in ['READY','REFUSED']):
            raise RuntimeError('Unsupported native host-control inspection')
        self.identity(value['initializationId'])
        if value['permission']=='NONE':
            if value['requestId'] is not None:raise RuntimeError('Unexpected native grant identity')
        else:self.identity(value['requestId'])
        return value

    def services(self):
        result=subprocess.run(['/usr/bin/systemctl','show',*UNITS,'--property=Id,MainPID,ActiveState,Job,NConnections'],
                              env=ENV,capture_output=True,text=True,timeout=15)
        if result.returncode:raise RuntimeError('Installed systemd service observation required')
        rows=[]
        for block in result.stdout.strip().split('\n\n'):
            fields=dict(line.split('=',1) for line in block.splitlines() if '=' in line)
            counter='NConnections' if fields.get('Id','').endswith('.socket') else 'MainPID'
            if (set(fields)!={'Id',counter,'ActiveState','Job'} or fields['Id'] not in UNITS
                    or not re.fullmatch('[0-9]{1,10}',fields[counter])
                    or fields['ActiveState'] not in ['active','reloading','inactive','failed','activating','deactivating','maintenance','refreshing']):
                raise RuntimeError('Unverified native service observation')
            rows.append({'unit':fields['Id'],'state':fields['ActiveState'],
                         'pid':int(fields['MainPID']) if counter=='MainPID' else None,
                         'connections':int(fields['NConnections']) if counter=='NConnections' else None,
                         'jobPending':bool(fields['Job'])})
        if len(rows)!=len(UNITS) or {row['unit'] for row in rows}!=set(UNITS):
            raise RuntimeError('Complete native service observation required')
        return rows

    def overview(self):
        value=self.inspect();rows=self.services()
        return {**value,'services':rows,'allStopped':self.stopped(rows)}

    def maintenance_review(self):
        value = self.invoke('inspect-maintenance')
        fields = {'schemaVersion', 'initializationId', 'identity', 'remoteEnabled',
                  'executions', 'transactions'}
        if (not isinstance(value, dict) or set(value) != fields or type(value['schemaVersion']) is not int
                or value['schemaVersion'] != 1
                or (value['remoteEnabled'] is not None and type(value['remoteEnabled']) is not bool)):
            raise RuntimeError('Unsupported gateway maintenance review')
        self.identity(value['initializationId'])
        identity = value['identity']
        if identity is not None and (
                not isinstance(identity, dict) or set(identity) != {'gatewayId', 'bindingGeneration', 'certificateSha256'}
                or not isinstance(identity['gatewayId'], str)
                or re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,127}', identity['gatewayId']) is None
                or not isinstance(identity['bindingGeneration'], str)
                or re.fullmatch('[1-9][0-9]{0,18}', identity['bindingGeneration']) is None
                or int(identity['bindingGeneration']) > 2**63 - 1
                or not isinstance(identity['certificateSha256'], str)
                or re.fullmatch('[a-f0-9]{64}', identity['certificateSha256']) is None):
            raise RuntimeError('Unsupported gateway maintenance identity')
        executions = value['executions']
        if executions is not None and (
                not isinstance(executions, dict) or any(re.fullmatch('[A-Z][A-Z0-9_]{0,40}', key) is None
                or type(count) is not int or not 0 <= count <= 1_000_000 for key, count in executions.items())):
            raise RuntimeError('Unsupported gateway maintenance execution counts')
        transactions = value['transactions']
        if (not isinstance(transactions, dict) or not 1 <= len(transactions) <= 32
                or any(re.fullmatch('[a-z][a-zA-Z-]{0,47}', domain) is None or not isinstance(state, str)
                       or re.fullmatch('[A-Z][A-Z0-9_]{0,47}', state) is None
                       for domain, state in transactions.items())):
            raise RuntimeError('Unsupported gateway maintenance transactions')
        return value

    @staticmethod
    def stopped(rows):
        return all(row['pid'] in [None,0] and row['connections'] in [None,0] and not row['jobPending']
                   and row['state'] in ['inactive','failed'] for row in rows)

    def inspect_transport(self):
        value=self.invoke('inspect-native-transport-endpoint')
        if set(value)!={'initializationId','state','requestId','originalEndpoint','endpoint'}:
            raise RuntimeError('Unexpected original transport inspection')
        self.identity(value['initializationId'])
        if value['state'] not in ('UNCONFIGURED','PENDING','CONFIGURED'):
            raise RuntimeError('Unknown transport configuration state')
        if value['state']=='UNCONFIGURED':
            if value['requestId'] is not None or value['endpoint']!=value['originalEndpoint']:
                raise RuntimeError('Unexpected transport operation')
        else:
            self.identity(value['requestId'])
        return {**value,'allStopped':self.stopped(self.services())}

    @staticmethod
    def transport_authority(endpoint):
        try:
            if (not isinstance(endpoint,str) or not 1<=len(endpoint)<=512
                    or any(not 33<=ord(char)<=126 for char in endpoint) or any(c in endpoint for c in '?#\\')):
                raise ValueError()
            parsed=urlsplit(endpoint)
            if (parsed.scheme!='https' or not parsed.hostname or '@' in parsed.netloc or parsed.netloc.endswith(':')
                    or parsed.path not in ('','/') or parsed.port==0):
                raise ValueError()
            return parsed.hostname,parsed.port or 443
        except ValueError:
            raise RuntimeError('An HTTPS hostname and port are required') from None

    def transport_request(self,action,operation,initialization,port=None,previous=None,endpoint=None):
        self.identity(initialization)
        self.identity(operation)
        if previous is not None:
            self.identity(previous)
        value=self.inspect_transport()
        if value['initializationId']!=initialization:
            raise RuntimeError('Different native transport installation')
        if action=='configure':
            if (value['state'] not in ('UNCONFIGURED','CONFIGURED') or value['requestId']!=previous
                    or (endpoint is None)==(port is None)):
                raise RuntimeError('Reviewed current transport operation and explicit address or port required')
            host,current_port=self.transport_authority(value['endpoint'])
            if endpoint is None:
                if type(port) is not int or not 1<=port<=65535:
                    raise RuntimeError('An explicit port from 1 to 65535 is required')
                authority='['+host+']' if ':' in host else host
                endpoint=f'https://{authority}:{port}'
            if self.transport_authority(endpoint)==(host,current_port):
                raise RuntimeError('Select a different HTTPS connection address')
            command='configure-native-transport-endpoint'
            extra=('--endpoint',endpoint)
            if previous is not None:
                extra+=('--previous-request-id',previous)
        elif (action=='complete' and previous is None and port is None and endpoint is None
              and value['state']=='PENDING' and value['requestId']==operation):
            command='complete-native-transport-endpoint'
            extra=()
        else:
            raise RuntimeError('Only the original pending transport operation may be completed')
        if not value['allStopped']:
            raise RuntimeError('Explicit stopped original services required')
        outcome=self.invoke(command,'--request-id',operation,'--initialization-id',initialization,*extra)
        if action=='configure' and outcome=={'schemaVersion':1,'requestId':operation,'state':'REJECTED',
                'reason':'TLS_AUTHORITY_UNVERIFIED','replayed':False}:
            if self.inspect_transport()!=value:
                raise RuntimeError('Current transport changed during TLS verification')
            return {**value,'rejectedRequestId':operation,'rejection':'TLS_AUTHORITY_UNVERIFIED'}
        if outcome.get('requestId')!=operation or outcome.get('state') not in ('APPLIED','UNKNOWN'):
            raise RuntimeError('Original transport outcome is unverified')
        observed=self.inspect_transport()
        if observed['initializationId']!=initialization or observed['requestId']!=operation:
            raise RuntimeError('Original transport outcome is unverified')
        return observed

    def request(self,action,operation,initialization):
        self.identity(initialization);self.identity(operation)
        current=self.inspect()
        if current['initializationId']!=initialization:
            raise RuntimeError('Different native installation; retain the saved request without querying it here')
        commands={'authorize':'authorize-kura-remote-switch','complete':'complete-kura-remote-switch',
                  'status':'kura-remote-switch-status'}
        if action not in commands:raise RuntimeError('Fixed native agent action required')
        if action=='authorize':
            if current['permission']!='NONE' or current['readiness']!='READY':
                raise RuntimeError('An ungranted, ready native profile is required')
        elif action=='complete' and (current['permission']!='PENDING' or current['requestId']!=operation):
            raise RuntimeError('Only the original pending native grant may be completed')
        if action in ('authorize','complete') and not self.stopped(self.services()):
            raise RuntimeError('Explicit stopped original services required')
        value=self.invoke(commands[action],'--request-id',operation,'--initialization-id',initialization)
        common={'schemaVersion','requestId','state','unitStarted','remoteEnabled','replayed'}
        fields=common|{'currentReadiness','canControl'} if isinstance(value,dict) and value.get('state')=='APPLIED' else common
        if (not isinstance(value,dict) or set(value)!=fields or type(value.get('schemaVersion')) is not int
                or value['schemaVersion']!=1 or value.get('requestId')!=operation
                or value.get('state') not in ['UNKNOWN','APPLIED'] or value.get('replayed') is not False
                or value.get('unitStarted') is not False or value.get('remoteEnabled') is not False
                or value['state']=='APPLIED' and (value['currentReadiness'] not in ['READY','REFUSED']
                    or type(value['canControl']) is not bool)):
            raise RuntimeError('Original native grant outcome is unverified')
        return value

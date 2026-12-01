"""Root-controlled, crash-persistent maintenance for installed console instances.

Host actions serialize separately from application writers. The writer lease is
exclusive while checking settlement and publishing a fence. Stop intents and
receipts belong to the original operation; an uncertain stop is never retried.
"""
from contextlib import contextmanager
import fcntl
import json
import os
import re
from pathlib import Path
import stat
import uuid

CONTROL = '/var/lib/yofc-console-maintenance'
PROVENANCE = '/usr/share/kura-management-console/local-command-provenance.json'
LEGACY_UNITS = ('kura-management-console.service', 'kura-management-console@.service')


class HostControl:
    def __init__(self, setup):
        self.setup = setup
        self.directory = setup.path(CONTROL)

    def provision(self):
        for path in [self.directory, self.directory/'operations']:
            try:
                path.mkdir(mode=0o755)
                path.chmod(0o755)
            except FileExistsError:
                pass
            info=path.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode & 0o022:
                raise RuntimeError('Maintenance controls must be protected by root')
        for name in ['host.lock','writers.lock']:
            path=self.directory/name
            try:
                descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
            except FileExistsError:
                self.read(name,raw=True)
            else:
                with os.fdopen(descriptor,'wb') as stream:
                    os.fchmod(stream.fileno(),0o644);stream.flush();os.fsync(stream.fileno())
        self.sync()

    def sync(self):
        descriptor=os.open(self.directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try: os.fsync(descriptor)
        finally: os.close(descriptor)

    def read(self,name,raw=False,optional=False):
        path=self.directory/name
        try: descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        except FileNotFoundError:
            # A dangling symlink is retained damage, not an absent fence.
            if optional and not path.is_symlink(): return None
            raise
        with os.fdopen(descriptor,'rb') as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode & 0o022 or info.st_size>65536:
                raise RuntimeError('Invalid maintenance control record')
            value=stream.read(65537)
            if len(value)>65536: raise RuntimeError('Maintenance control record too large')
        return value if raw else json.loads(value)

    def write(self,name,value,new=False):
        destination=self.directory/name
        temporary=destination.with_name('.'+destination.name+'.'+uuid.uuid4().hex)
        descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        try:
            with os.fdopen(descriptor,'wb') as stream:
                os.fchmod(stream.fileno(),0o644)
                stream.write((json.dumps(value,sort_keys=True)+'\n').encode());stream.flush();os.fsync(stream.fileno())
            if new: os.link(temporary,destination,follow_symlinks=False)
            else: os.replace(temporary,destination)
            parent=os.open(destination.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try: os.fsync(parent)
            finally: os.close(parent)
        finally:
            temporary.unlink(missing_ok=True)

    @contextmanager
    def locked(self,writers=False,shared=False):
        self.provision()
        name='writers.lock' if writers else 'host.lock'
        self.read(name,raw=True)
        descriptor=os.open(self.directory/name,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            try: fcntl.flock(descriptor,(fcntl.LOCK_SH if shared else fcntl.LOCK_EX)|fcntl.LOCK_NB)
            except BlockingIOError: raise RuntimeError('Maintenance is busy; no stop was accepted') from None
            yield
        finally: os.close(descriptor)

    @staticmethod
    def identity(value):
        parsed=uuid.UUID(value)
        if not parsed.int or str(parsed)!=value: raise RuntimeError('Use the original maintenance UUID')
        return value

    def active(self):
        value=self.read('active.json',optional=True)
        if value is not None:
            self.identity(value['operationId'])
            if value.get('schemaVersion')!=1 or value.get('phase')!='FROZEN':
                raise RuntimeError('Invalid maintenance fence; preserve it')
        return value

    def journal(self,identity):
        identity=self.identity(identity)
        value=self.read('operations/'+identity+'.json')
        if value.get('operationId')!=identity or value.get('schemaVersion')!=1:
            raise RuntimeError('Maintenance journal mismatch')
        return value

    def save(self,value,new=False):
        self.write('operations/'+self.identity(value['operationId'])+'.json',value,new)

    def status(self):
        if not self.directory.exists(): return {'active':None,'activeFencePresent':False}
        active=self.active()
        if active is not None:return {'active':self.journal(active['operationId']),'activeFencePresent':True}
        hold=self.package_hold()
        if hold is not None:
            return {'active':{**self.journal(hold['operationId']),'phase':'PACKAGE_FINALIZATION'},
                    'activeFencePresent':False,'packageOperationId':hold['packageOperationId']}
        unresolved=self.unresolved()
        if unresolved:
            return {'active':{**unresolved[0],'phase':'UNKNOWN'},'activeFencePresent':False,'unresolvedIds':[value['operationId'] for value in unresolved]}
        return {'active':None,'activeFencePresent':False}

    def unresolved(self):
        result=[]
        for path in sorted((self.directory/'operations').glob('*.json')):
            identity=self.identity(path.stem);value=self.journal(identity)
            if value['phase']!='COMPLETE':result.append(value)
        return result

    def participants(self, journal=None):
        units = set(self.setup.template_units())
        selected = type(self.setup)
        dormant = journal.get('disabledDormantUnits', []) if journal is not None else []
        for unit in dormant:
            instance = self.setup.instance_from_unit(unit)
            if instance is None or unit not in journal['units']:
                raise RuntimeError('Invalid original dormant console participant')
            item = selected(self.setup.root, self.setup.run, instance)
            if any(item.path(path).exists() for path in (item.config, item.state)):
                raise RuntimeError('A dormant console participant acquired state during removal')
            units.add(unit)
        names = [None] + [self.setup.instance_from_unit(unit) for unit in sorted(units)]
        return [selected(self.setup.root, self.setup.run, name) for name in names]

    def state(self,setup):
        result=setup.systemctl('show',setup.unit,'-p','ActiveState','-p','MainPID','-p','Job')
        if result is None: raise RuntimeError('A running systemd host is required')
        fields=dict(line.split('=',1) for line in result.stdout.splitlines() if '=' in line)
        if not {'ActiveState','MainPID','Job'}<=fields.keys(): raise RuntimeError('Incomplete service observation')
        return fields

    @staticmethod
    def stopped(fields):
        return fields['ActiveState'] in ['inactive','failed'] and fields['MainPID']=='0' and not fields['Job']

    def supported(self):
        path=self.setup.path(PROVENANCE)
        if not path.exists(): return False
        record=self.setup.verify_local_command('installation-maintenance-check')
        return record.get('maintenanceProtocolVersion')==1

    def verify_active_participants(self,participants):
        record=self.setup.verify_local_command('installation-maintenance-check')
        for item in participants:
            fields=self.state(item)
            if self.stopped(fields):continue
            pid=fields['MainPID']
            if fields['ActiveState']!='active' or fields['Job'] or not re.fullmatch(r'[1-9][0-9]*',pid):
                raise RuntimeError('Participant startup or shutdown is unsettled')
            digest=item.active_process_digest(pid)
            if digest!=record['binarySha256']:
                raise RuntimeError('A running participant does not implement the installed maintenance protocol')

    @contextmanager
    def starting(self):
        with self.locked(),self.locked(writers=True,shared=True):
            if self.status()['active'] is not None: raise RuntimeError('Maintenance is frozen; observe the original operation')
            self.require_configured_package()
            yield

    def debian_configure_receipt(self):
        receipt = self.read('debian-configure.json', optional=True)
        if receipt is not None:
            self.identity(receipt['operationId'])
            if receipt.get('schemaVersion') != 1 or not isinstance(receipt.get('context'), dict):
                raise RuntimeError('Original Debian configure proof is invalid')
        return receipt

    def require_configured_package(self):
        # Older installations have no direct-dpkg configure proof.
        if self.debian_configure_receipt() is not None and self.setup.debian_package_state()[1] != 'installed':
            raise RuntimeError('Wait for dpkg to finish the original configuration')

    def begin(self,identity,offline_legacy=False,require_stopped=False):
        identity=self.identity(identity)
        with self.locked(),self.locked(writers=True):
            active=self.active()
            if active is not None:
                if active['operationId']!=identity: raise RuntimeError('Another original maintenance operation is active')
                return self.journal(identity)  # Observation only.
            if self.package_hold() is not None:
                raise RuntimeError('Finish the original verified package release first')
            prior_configure = self.debian_configure_receipt()
            if prior_configure is not None and self.setup.debian_package_state() == (
                    prior_configure['context'].get('version'), 'half-configured'):
                raise RuntimeError('Finish the original Debian configuration before maintenance')
            if self.read('operations/'+identity+'.json',optional=True) is not None:
                raise RuntimeError('A maintenance operation ID cannot be reused')
            if self.unresolved():raise RuntimeError('An original maintenance journal has an uncertain outcome')
            participants=self.participants()
            if require_stopped and not all(self.stopped(self.state(item)) for item in participants):
                raise RuntimeError('Native package installation never implicitly stops a center')
            supported=self.supported()
            if supported:self.verify_active_participants(participants)
            fresh=not self.setup.path('/usr/bin/yofc-management-console').exists() and not any(
                item.path(item.state).exists() for item in participants)
            if not supported and not fresh:
                if not offline_legacy or not all(self.stopped(self.state(item)) for item in participants):
                    raise RuntimeError('Old packages require explicit offline adoption; no stop was accepted')
            # The writer lease is exclusive during all authoritative DB/journal checks.
            self.setup.guard_all_instances()
            value={'schemaVersion':1,'operationId':identity,'phase':'FROZEN',
                   'units':[item.unit for item in participants],'stopIntents':{},'stopReceipts':{},
                   'offlineLegacy':not supported and not fresh,'ownedMasks':[]}
            self.save(value,new=True)
            self.write('active.json',{'schemaVersion':1,'operationId':identity,'phase':'FROZEN','scope':'native-host'},new=True)
            if value['offlineLegacy']:
                # Old binaries do not honor writer leases. Do not stop them. Mask
                # the default and template, then verify no prior job/process survived.
                # An uncertain mask/adoption is retained for explicit review.
                value['phase']='ADOPTION_INTENT';self.save(value)
                for unit in ['kura-management-console.service','kura-management-console@.service']:
                    mask=self.setup.path('/run/systemd/system')/unit
                    if mask.is_symlink() and os.readlink(mask)=='/dev/null': continue
                    if mask.exists() or mask.is_symlink(): raise RuntimeError('Existing runtime unit override requires review')
                    value['ownedMasks'].append(unit);self.save(value)
                    self.setup.systemctl('mask','--runtime',unit)
                if [item.unit for item in self.participants()]!=value['units'] or not all(
                        self.stopped(self.state(item)) for item in self.participants()):
                    raise RuntimeError('Offline adoption cannot be verified; no stop will be issued')
                self.setup.guard_all_instances()
                value['phase']='FROZEN';self.save(value)
            return value

    def adopt_live_legacy(self, identity):
        identity = self.identity(identity)
        with self.locked(), self.locked(writers=True):
            active = self.active()
            if active is not None:
                if active['operationId'] != identity:
                    raise RuntimeError('Another original maintenance operation is active')
                return self.journal(identity)
            if (self.package_hold() is not None or self.unresolved()
                    or self.read('operations/' + identity + '.json', optional=True) is not None):
                raise RuntimeError('Retain the original maintenance context')
            if self.supported() or [item.unit for item in self.participants()] != [LEGACY_UNITS[0]]:
                raise RuntimeError('Live protocol-0 admission requires the reviewed single legacy service')
            pin = self.setup.legacy_upgrade_pin()
            self.setup.verify_legacy_upgrade_pin(pin)
            before = self.state(self.setup)
            if before['ActiveState'] != 'active' or before['Job'] or self.stopped(before):
                raise RuntimeError('The original legacy service must be active and settled')
            descriptor = self.setup.systemctl('show', '--all', self.setup.unit, '-p', 'FragmentPath',
                                              '-p', 'DropInPaths', '-p', 'InvocationID', '-p', 'KillMode',
                                              '-p', 'ExecStop', '-p', 'ExecStopPost')
            invocation = dict(line.split('=', 1) for line in descriptor.stdout.splitlines() if '=' in line)
            if (invocation.get('FragmentPath') != '/usr/lib/systemd/system/' + LEGACY_UNITS[0]
                    or set(invocation.get('DropInPaths', '').split()) != pin['dropInSha256'].keys()
                    or invocation.get('KillMode') != 'control-group'
                    or invocation.get('ExecStop') or invocation.get('ExecStopPost')
                    or not re.fullmatch('[a-f0-9]{32}', invocation.get('InvocationID', ''))
                    or self.setup.active_process_digest(before['MainPID']) != pin['binarySha256']):
                raise RuntimeError('Legacy service executable or unit invocation differs')
            uri = self.setup.settings(runtime=False)['DATABASE_URL']
            self.setup.verify_legacy_database_process(before['MainPID'], uri)
            root = self.setup.root.stat()
            boot = self.setup.path('/proc/sys/kernel/random/boot_id').read_text().strip()
            self.identity(boot)
            masks = self.setup.path('/etc/systemd/system')
            if any((masks / unit).exists() or (masks / unit).is_symlink() for unit in LEGACY_UNITS):
                raise RuntimeError('Existing persistent console unit override requires review')
            with self.setup.legacy_database_guard(uri) as verify_guard:
                if self.state(self.setup) != before:
                    raise RuntimeError('Legacy service changed while acquiring the PostgreSQL guard')
                self.setup.verify_legacy_upgrade_pin(pin)
                value = {'schemaVersion': 1, 'operationId': identity, 'phase': 'ADOPTION_INTENT',
                         'units': [LEGACY_UNITS[0]], 'stopIntents': {}, 'stopReceipts': {},
                         'ownedMasks': [], 'offlineLegacy': False, 'legacyLive': pin,
                         'legacyRoot': {'device': root.st_dev, 'inode': root.st_ino}, 'legacyBootId': boot}
                self.save(value, new=True)
                self.write('active.json', {'schemaVersion': 1, 'operationId': identity,
                                           'phase': 'FROZEN', 'scope': 'native-host'}, new=True)
                for unit in LEGACY_UNITS:
                    value['ownedMasks'].append(unit)
                    self.save(value)
                    self.setup.systemctl('mask', unit)
                    if not (masks / unit).is_symlink() or os.readlink(masks / unit) != '/dev/null':
                        raise RuntimeError('Persistent legacy restart mask is unverified')
                descriptor = os.open(masks, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
                verify_guard()
                observed = self.setup.systemctl('show', self.setup.unit, '-p', 'InvocationID')
                if self.state(self.setup) != before or 'InvocationID=' + invocation['InvocationID'] not in observed.stdout.splitlines():
                    raise RuntimeError('Legacy service changed before stop; retain the original fence')
                value['phase'] = 'STOPPING'
                value['stopIntents'][self.setup.unit] = {'before': before, 'commandWillBeIssued': True,
                                                        'invocationId': invocation['InvocationID']}
                self.save(value)
                returned = self.setup.systemctl('stop', self.setup.unit)
                after = self.state(self.setup)
                if returned is None or returned.returncode != 0 or not self.stopped(after):
                    raise RuntimeError('Legacy stop outcome is UNKNOWN; retain the original intent')
                verify_guard()
                value['stopReceipts'][self.setup.unit] = {'state': 'APPLIED', 'commandIssued': True,
                                                         'returncode': 0, 'after': after,
                                                         'postgresGuardVerifiedAfterStop': True}
                value['phase'] = 'STOPPED'
                self.save(value)
                return value

    def verify_stopped_legacy(self, value):
        if value is None or value['phase'] != 'STOPPED' or 'legacyLive' not in value:
            raise RuntimeError('Original verified protocol-0 stop required')
        self.setup.verify_legacy_upgrade_pin(value['legacyLive'])
        root = self.setup.root.stat()
        if value.get('legacyRoot') != {'device': root.st_dev, 'inode': root.st_ino}:
            raise RuntimeError('The original protocol-0 Root is required')
        masks = self.setup.path('/etc/systemd/system')
        if (value['ownedMasks'] != list(LEGACY_UNITS)
                or any(not (masks / unit).is_symlink() or os.readlink(masks / unit) != '/dev/null'
                       for unit in LEGACY_UNITS)
                or value['stopReceipts'].get(LEGACY_UNITS[0], {}).get('postgresGuardVerifiedAfterStop') is not True):
            raise RuntimeError('Original protocol-0 stop, database guard and persistent masks are required')
        self.stopped_participants(value)

    def stop(self,identity,require_stopped=False):
        with self.locked(),self.locked(writers=True):
            active=self.active()
            if active is None or active['operationId']!=identity: raise RuntimeError('Original maintenance fence required')
            value=self.journal(identity)
            if value['phase']=='STOPPED':
                if require_stopped:
                    self.stopped_participants(value)
                return value
            if value['phase']!='FROZEN' or value['stopIntents']:
                raise RuntimeError('Original stop outcome is UNKNOWN; do not repeat it')
            if [item.unit for item in self.participants()]!=value['units']: raise RuntimeError('Maintenance participant inventory changed')
            self.setup.guard_all_instances()
            if require_stopped and not all(self.stopped(self.state(item)) for item in self.participants()):
                raise RuntimeError('Native package installation never implicitly stops a center')
            for item in self.participants():
                fields=self.state(item)
                issued=not self.stopped(fields)
                if issued and require_stopped:
                    raise RuntimeError('Native package installation never implicitly stops a center')
                value['stopIntents'][item.unit]={'before':fields,'commandWillBeIssued':issued};value['phase']='STOPPING';self.save(value)
                returned=None
                if issued:
                    returned=item.systemctl('stop',item.unit)
                    if returned is None or returned.returncode!=0:raise RuntimeError('Stop outcome is UNKNOWN; preserve the original intent')
                after=self.state(item)
                if not self.stopped(after): raise RuntimeError('Stop outcome is UNKNOWN; preserve the original intent')
                value['stopReceipts'][item.unit]={'state':'APPLIED','commandIssued':issued,
                    'returncode':returned.returncode if issued else None,'after':after};self.save(value)
            self.setup.guard_all_instances()
            value['phase']='STOPPED';self.save(value)
            return value

    def stopped_participants(self, value):
        participants = self.participants(value)
        if [item.unit for item in participants]!=value['units'] or not all(
                self.stopped(self.state(item)) for item in participants):
            raise RuntimeError('All original participants must be verifiably stopped')
        return participants

    def disable_for_removal(self, identity):
        with self.locked(),self.locked(writers=True):
            active = self.active()
            value = self.journal(identity)
            if active is None or active['operationId']!=identity or value['phase']!='STOPPED' \
                    or value['stopIntents'].keys()!=value['stopReceipts'].keys():
                raise RuntimeError('Original maintenance stop required for package removal')
            enabled = ('enabled', 'enabled-runtime')
            participants = self.stopped_participants(value)
            enablement = [(item, item.removal_enablement()) for item in participants]
            dormant = set(value.get('disabledDormantUnits', []))
            for item, state in enablement:
                if state in enabled and item.instance_from_unit(item.unit) is not None and not any(
                        item.path(path).exists() for path in (item.config, item.state)):
                    dormant.add(item.unit)
            if dormant and sorted(dormant)!=value.get('disabledDormantUnits'):
                value['disabledDormantUnits'] = sorted(dormant)
                self.save(value)
            for item, state in enablement:
                if state=='enabled':
                    item.systemctl('disable', item.unit)
                    state = item.removal_enablement()
                if state=='enabled-runtime':
                    item.systemctl('disable', '--runtime', item.unit)
            self.stopped_participants(value)
            if any(item.removal_enablement() in enabled for item in participants):
                raise RuntimeError('Original console units remain enabled after package removal preparation')

    def cancel(self,identity,finalize_only=False):
        """Retire the original UUID, fencing even a delayed GUI request.

        This never retries a stop and never asserts transport non-delivery. A
        native stop intent, offline mask/adoption or uncertain native action
        forbids cancellation. An absent request gets a durable tombstone so a
        delayed begin cannot resurrect it. COMPLETE keeps protocol-1 readers
        compatible; outcome distinguishes cancellation from successful upkeep.
        """
        identity=self.identity(identity)
        with self.locked(),self.locked(writers=True):
            active=self.active()
            value=self.read('operations/'+identity+'.json',optional=True)
            if value is None:
                if finalize_only:raise RuntimeError('A verified cancellation receipt is required')
                if active is not None and active['operationId']==identity:
                    raise RuntimeError('Original journal missing; retain its fence')
                value={'schemaVersion':1,'operationId':identity,'phase':'COMPLETE',
                       'outcome':'CANCELLED_BEFORE_ACCEPTANCE','lateActionsFenced':True,
                       'transportNonDeliveryCertified':False,'units':[],
                       'stopIntents':{},'stopReceipts':{},'ownedMasks':[],'offlineLegacy':False}
                self.save(value,new=True)
                return value  # Another operation's fence is never removed.
            value=self.journal(identity)
            cancelled=value['phase']=='COMPLETE' and value.get('outcome') in [
                'CANCELLED_BEFORE_ACCEPTANCE','CANCELLED_BEFORE_STOP_INTENT']
            if finalize_only and not cancelled:raise RuntimeError('A verified cancellation receipt is required')
            if cancelled and (active is None or active['operationId']!=identity):return value
            if active is not None and active['operationId']!=identity:
                raise RuntimeError('Another original maintenance operation is active')
            if not cancelled and (value['phase']!='FROZEN' or value['stopIntents'] or
                    value['stopReceipts'] or value['offlineLegacy'] or value['ownedMasks']):
                raise RuntimeError('A native action may have entered; retain the original operation')
            participants=self.participants()
            if [item.unit for item in participants]!=value['units']:
                raise RuntimeError('Maintenance participant inventory changed')
            if not self.supported():raise RuntimeError('Verified maintenance protocol is required')
            self.verify_active_participants(participants)
            fields={item.unit:self.state(item) for item in participants}
            if not all(row['ActiveState']=='active' and row['MainPID']!='0' and not row['Job'] for row in fields.values()):
                raise RuntimeError('Cancellation requires all original services to remain active')
            self.setup.guard_all_instances()
            if not cancelled:
                value.update(phase='COMPLETE',outcome='CANCELLED_BEFORE_STOP_INTENT',
                             lateActionsFenced=True,transportNonDeliveryCertified=False,
                             cancellationServiceObservations=fields)
                self.save(value)  # Retire first; a later stop rejects this phase.
            if active is not None:
                (self.directory/'active.json').unlink();self.sync()
            return value  # No stop/start/restart/enable is issued.

    def complete(self,identity,expected_binary=None,expected_source=None,*,debian=None):
        with self.locked(),self.locked(writers=True):
            active=self.active()
            prior_configure = self.debian_configure_receipt() if debian is not None else None
            if active is None and debian is not None:
                if prior_configure is None or prior_configure['context'] != debian:
                    raise RuntimeError('Exact original Debian configure proof required')
                identity = prior_configure['operationId']
            value=self.journal(identity)
            if active is None and debian is None:
                if value['phase']!='COMPLETE': raise RuntimeError('Original completion receipt missing')
                return value
            allowed = ['FROZEN','STOPPED','COMPLETE'] if debian is None else ['STOPPED','COMPLETE']
            if (active is not None and active['operationId']!=identity) or value['phase'] not in allowed:
                raise RuntimeError('Maintenance has an uncertain outcome; retain the fence')
            self.stopped_participants(value)
            if value['stopIntents'].keys()!=value['stopReceipts'].keys(): raise RuntimeError('A stop receipt is missing')
            record=self.setup.verify_local_command('installation-maintenance-check')
            hold=self.package_hold()
            if hold is not None and (hold['operationId']!=identity or record.get('hostPackageFenceProtocolVersion')!=1
                    or record['binarySha256']!=hold['binarySha256']
                    or record['sourceManifestSha256']!=hold['sourceManifestSha256']):
                raise RuntimeError('Original approved package completion differs')
            if record.get('maintenanceProtocolVersion')!=1 or (expected_binary and record['binarySha256']!=expected_binary) \
                    or (expected_source and record['sourceManifestSha256']!=expected_source):
                raise RuntimeError('Installed maintenance protocol or target payload cannot be verified')
            payload = {'maintenanceProtocolVersion':1,'binarySha256':record['binarySha256'],
                       'sourceManifestSha256':record['sourceManifestSha256']}
            if active is None:
                if hold is not None or value['phase']!='COMPLETE' or value.get('debianConfigure')!=debian \
                        or value.get('verifiedPayload')!=payload or 'outcome' in value:
                    raise RuntimeError('Original Debian configuration completion differs')
                return value
            self.setup.guard_all_instances()
            if debian is not None and hold is None:
                proof = {'schemaVersion':1, 'operationId':identity, 'context':debian}
                if prior_configure != proof:
                    if value['phase']=='COMPLETE' or (prior_configure is not None and
                            prior_configure['operationId']==identity):
                        raise RuntimeError('Original Debian configuration changed')
                    if prior_configure is not None:
                        previous = self.journal(prior_configure['operationId'])
                        if previous['phase']!='COMPLETE' or previous.get('debianConfigure')!=prior_configure['context']:
                            raise RuntimeError('Previous Debian configuration has no completion proof')
                    self.write('debian-configure.json', proof, new=prior_configure is None)
                if value['phase']=='COMPLETE':
                    if value.get('debianConfigure')!=debian or value.get('verifiedPayload')!=payload:
                        raise RuntimeError('Original Debian configuration completion differs')
                    (self.directory/'active.json').unlink();self.sync()
                    return value
                value['debianConfigure'] = debian
            if hold is not None and value['phase'] == 'COMPLETE':
                if value.get('verifiedPayload') != payload or 'outcome' in value:
                    raise RuntimeError('Original package completion differs')
                if 'packageInstallOperationId' in value:
                    if value['packageInstallOperationId'] != hold['packageOperationId']:
                        raise RuntimeError('Original package operation differs')
                    return value
                # Older postinst versions saved COMPLETE before linking the held
                # package job. Recover only while that original install is fenced.
                package = self.package_receipt(hold['packageOperationId'])
                if package.get('maintenanceOperationId') != identity or package.get('phase') != 'RUNNING' \
                        or package.get('installIntent') != {'packageSha256': hold['packageSha256']} \
                        or any(package.get('package', {}).get(key) != hold[held] for key, held in (
                            ('archiveSha256', 'packageSha256'), ('binarySha256', 'binarySha256'),
                            ('sourceManifestSha256', 'sourceManifestSha256'))):
                    raise RuntimeError('Original held package install intent required')
            if value['ownedMasks'] and value['phase']!='COMPLETE':
                value['phase']='UNMASKING';self.save(value)
            for unit in value['ownedMasks'] if value['phase']!='COMPLETE' else []:
                persistent = 'legacyLive' in value
                mask = self.setup.path('/etc/systemd/system' if persistent else '/run/systemd/system') / unit
                # Setup.path deliberately rejects symlinks; inspect the mask via its trusted parent.
                if mask.is_symlink() and os.readlink(mask) == '/dev/null':
                    self.setup.systemctl('unmask', *([] if persistent else ['--runtime']), unit)
                elif persistent or mask.exists() or mask.is_symlink():
                    raise RuntimeError('Maintenance mask changed')
            value['verifiedPayload']=payload
            if hold is not None:
                value['packageInstallOperationId'] = hold['packageOperationId']
            value['phase'] = 'COMPLETE'
            self.save(value)
            if hold is not None:
                return value  # dpkg's own receipt is still required before release.
            (self.directory/'active.json').unlink();self.sync()
            return value  # No enable/start/restart is performed.

    def package_hold(self):
        value=self.read('package-install.json',optional=True)
        if value is None:return None
        if value.get('schemaVersion')!=1 or any(not re.fullmatch(r'[a-f0-9]{64}',value.get(key,''))
                for key in ['packageSha256','binarySha256','sourceManifestSha256']):
            raise RuntimeError('Invalid retained package hold')
        self.identity(value['operationId']);self.identity(value['packageOperationId'])
        return value

    def hold_package(self,identity,package_operation,package):
        """Hold the existing writer fence across dpkg and its final receipt."""
        self.identity(identity);self.identity(package_operation)
        with self.locked(),self.locked(writers=True):
            active=self.active();value=self.journal(identity)
            if active is None or active['operationId']!=identity or value['phase']!='STOPPED' \
                    or value['stopIntents'].keys()!=value['stopReceipts'].keys():
                raise RuntimeError('All original stopped participants and receipts required')
            self.stopped_participants(value)
            if 'legacyLive' in value:
                self.verify_stopped_legacy(value)
            self.setup.guard_all_instances()
            hold={'schemaVersion':1,'operationId':identity,'packageOperationId':package_operation,
                  'packageSha256':package['archiveSha256'],'binarySha256':package['binarySha256'],
                  'sourceManifestSha256':package['sourceManifestSha256']}
            old=self.package_hold()
            if old is not None:
                if old!=hold:raise RuntimeError('Another original package hold exists')
                return old
            self.write('package-install.json',hold,new=True)
            return hold

    def package_receipt(self,package_operation):
        self.identity(package_operation)
        path=self.setup.path('/var/lib/yofc-console-native-packages/operations/'+package_operation+'.json')
        descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(descriptor,'rb') as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o077 or info.st_size>4*1024*1024:
                raise RuntimeError('Root-private original package receipt required')
            package=json.loads(stream.read(4*1024*1024+1))
        if package.get('schemaVersion') != 1 or package.get('operationId') != package_operation:
            raise RuntimeError('Original native package operation differs')
        return package

    def release_package(self,identity,package_operation):
        """Release only a verified, successful original native package job.

        No command is inferred from installed files. NativeAPPLIED, the actual
        dpkg return receipt and the matching postinst receipt must all exist.
        This action never installs, stops, starts or repeats an unknown command.
        """
        self.identity(identity);self.identity(package_operation)
        with self.locked(),self.locked(writers=True):
            package=self.package_receipt(package_operation)
            value=self.journal(identity)
            if package.get('maintenanceOperationId')!=identity or package.get('phase')!='APPLIED' \
                    or package.get('installReceipt')!={'commandReturnedSuccess':True} \
                    or value['phase']!='COMPLETE' or value.get('packageInstallOperationId')!=package_operation \
                    or value.get('verifiedPayload')!=package.get('verifiedPayload'):
                raise RuntimeError('Exact original package and post-install receipts required')
            expected={'maintenanceProtocolVersion':1,'binarySha256':package['package']['binarySha256'],
                      'sourceManifestSha256':package['package']['sourceManifestSha256']}
            if value.get('verifiedPayload')!=expected:raise RuntimeError('Approved native payload differs')
            active=self.active();hold=self.package_hold()
            if active is None and hold is None:return value
            if hold is None or hold['operationId']!=identity or hold['packageOperationId']!=package_operation \
                    or hold['packageSha256']!=package['package']['archiveSha256'] \
                    or hold['binarySha256']!=expected['binarySha256'] \
                    or hold['sourceManifestSha256']!=expected['sourceManifestSha256']:
                raise RuntimeError('Original package hold differs')
            if active is not None:
                if active['operationId']!=identity:
                    raise RuntimeError('Original stopped participants required for package release')
                self.stopped_participants(value)
                self.setup.guard_all_instances()
                (self.directory/'active.json').unlink();self.sync()
            (self.directory/'package-install.json').unlink();self.sync()
            return value

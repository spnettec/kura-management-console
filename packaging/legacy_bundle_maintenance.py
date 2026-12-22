"""Maintenance and single dispatch of a retained legacy identity bundle."""
from hashlib import sha256
import os
import re

from agent_control import ENV, SHARE
from agent_maintenance import AgentMaintenance, digest

LEGACY_STATE = '/var/lib/kura-management-agent'
UNIT = 'kura-management-agent.service'
BINARY = '/usr/bin/yofc-management-agent'
DIRECTORY = '/var/lib/yofc-legacy-bundle-maintenance'
RECORD = 'operation.json'


class LegacyBundleMaintenance(AgentMaintenance):
    def __init__(self, agent):
        super().__init__(agent)
        self.store.directory = agent.setup.path(DIRECTORY)

    def legacy_context(self):
        if self.agent.protected(SHARE + 'package-v1') != b'kura-management-agent-v1\n':
            raise RuntimeError('Installed legacy-root-v1 package required')
        manifest_raw = self.agent.protected(SHARE + 'source-manifest.json')
        manifest = self.agent.decode(manifest_raw)
        fence = self.agent.decode(self.agent.protected(SHARE + 'root-fence.json'))
        pins = {row['path']: row['sha256'] for row in manifest['sourceFiles']}
        setup_sha, pair = self.agent.admin_digest('legacy-root-v1')
        unit_path = '/usr/lib/systemd/system/' + UNIT
        wrapper = self.agent.protected('/usr/sbin/kura-agent-setup', modes=(0o755,))
        if (wrapper != b'#!/bin/sh\nexec /usr/lib/kura-management-agent/yofc-agent-admin legacy "$@"\n'
                or manifest.get('schemaVersion') != 2 or len(pins) != len(manifest['sourceFiles'])
                or fence['sourceManifestSha256'] != sha256(manifest_raw).hexdigest()
                or fence['setupSha256'] != setup_sha or not pins.get('src/bin/yofc-agent-admin.rs')
                or any(pair.get(key) != fence[key] for key in ('binarySha256', 'bridgeSha256'))
                or sha256(self.agent.protected(unit_path)).hexdigest() != pins.get('packaging/' + UNIT)):
            raise RuntimeError('Installed legacy source and fixed unit could not be verified')
        result = self.agent.setup.run(['/usr/bin/systemctl', 'show', UNIT,
            '--property=Id,LoadState,ActiveState,MainPID,Job,FragmentPath,DropInPaths,UnitFileState'],
            env=ENV, capture_output=True, text=True, timeout=10, check=True)
        unit = dict(line.split('=', 1) for line in result.stdout.splitlines())
        if (unit['Id'] != UNIT or unit['LoadState'] != 'loaded' or unit['Job']
                or unit['FragmentPath'] not in (unit_path, '/lib/systemd/system/' + UNIT)
                or set(unit['DropInPaths'].split()) - {'/run/systemd/system/service.d/zzz-lxc-service.conf'}
                or not re.fullmatch('[0-9]{1,10}', unit['MainPID'])):
            raise RuntimeError('Original legacy systemd unit is unsettled')
        scope = self.inspect_agent('inspect-local-bundle-scope')
        if (not re.fullmatch('[a-f0-9]{64}', scope['scopeSha256'])
                or type(scope['stateGid']) is not int or not 0 <= scope['stateGid'] < 4294967295):
            raise RuntimeError('Original legacy install scope could not be verified')
        return {**scope, 'sourceSha256': fence['sourceManifestSha256'], 'binarySha256': fence['binarySha256']}, unit

    def inspect_agent(self, action):
        result = self.agent.setup.run(['/usr/sbin/kura-agent-setup', action], env=ENV,
                                      capture_output=True, check=True, timeout=30)
        return self.agent.decode(result.stdout)

    def observe(self):
        record = self.store.read(RECORD, optional=True)
        return None if record is None else self.legacy_view(record, *self.legacy_context())

    def review(self, request=None):
        scope, unit = self.legacy_context()
        record = self.store.read(RECORD, optional=True)
        if record is not None:
            active = self.legacy_view(record, scope, unit)
            if request is not None and active['state'] == 'STOPPED':
                if self.agent.signed_legacy_certificate(request, apply=False) != active['bundle']:
                    raise RuntimeError('The signed material differs from the original stopped operation')
            return {'review': None, 'active': active}
        if request is None:
            reviewed = self.inspect_agent('review-local-bundle-maintenance')
        else:
            reviewed = self.inspect_agent('review-local-csr-maintenance')
            signed = self.agent.signed_legacy_certificate(request, apply=False)
            if reviewed.pop('csrSha256') != signed['csrSha256']:
                raise RuntimeError('Original CSR changed during maintenance review')
            reviewed['bundle'] = signed
        if reviewed['scope']['scopeSha256'] != scope['scopeSha256'] or self.legacy_context() != (scope, unit):
            raise RuntimeError('Legacy gateway changed during bundle review')
        return {'review': {**reviewed, 'canStop': self.admitted(reviewed, unit),
                           'reviewSha256': digest([scope, unit, reviewed])}, 'active': None}

    @staticmethod
    def admitted(review, unit):
        counts = review['executions']
        return (unit['ActiveState'] == 'active' and int(unit['MainPID']) > 0
                and review['remoteEnabled'] is False and review['transactionsSettled'] is True
                and isinstance(counts, dict) and set(counts) <= {
                    'SUCCEEDED', 'FAILED', 'EXPIRED', 'ROLLED_BACK', 'CANCELLED'})

    def original_import(self, record):
        marker = self.agent.setup.path('/etc/kura-management-agent/.identity-installing')
        receipt = self.agent.setup.path('/etc/kura-management-agent/.identity-installed.json')
        if not marker.exists() and not receipt.exists():
            return None
        value = self.agent.recover_local_import()
        expected = record['intent']['bundle']
        if any(value.get(key) != expected.get(key) for key in (
                'bundleSha256', 'gatewayId', 'endpoint', 'fingerprint', 'csrSha256')):
            raise RuntimeError('Original agent import does not match the maintained bundle')
        return value

    def legacy_view(self, record, scope, unit):
        if type(record.get('schemaVersion')) is not int or record['schemaVersion'] != 1:
            raise RuntimeError('Original legacy maintenance record is unavailable')
        self.agent.identity(record['operationId'])
        intent = record['intent']
        if intent['scope'] != scope or intent['enablement'] != unit['UnitFileState']:
            raise RuntimeError('Different legacy installation or boot policy')
        if (record.get('stopReceipt') not in (None, digest(intent))
                or record.get('importIntent') not in (None, intent['bundle']['bundleSha256'])):
            raise RuntimeError('Original legacy stop receipt differs')
        original = self.original_import(record) if record.get('importIntent') else None
        start = record.get('activationIntent')
        if record.get('activationReceipt') is not None:
            if not start or record['activationReceipt'] != digest(start):
                raise RuntimeError('Original legacy activation receipt differs')
            state = 'ACTIVATED'
        elif start or not record.get('stopReceipt'):
            state = 'UNKNOWN'
        elif original is not None:
            state = 'IMPORTED' if original['state'] == 'COMPLETE' else 'IMPORT_PENDING'
        else:
            state = 'UNKNOWN' if record.get('importIntent') else 'STOPPED'
        return {'operationId': record['operationId'], 'bundle': intent['bundle'], 'state': state,
                'currentStopped': unit['ActiveState'] == 'inactive' and unit['MainPID'] == '0',
                'importOperationId': original['operationId'] if original is not None else None}

    def stop(self, operation, reviewed, request=None):
        self.agent.identity(operation)
        with self.store.locked():
            scope, unit = self.legacy_context()
            record = self.store.read(RECORD, optional=True)
            if record is not None:
                if record['operationId'] != operation or record['intent']['reviewSha256'] != reviewed:
                    raise RuntimeError('Preserve the original legacy maintenance ID')
                return self.legacy_view(record, scope, unit)
            lock_owner = {'nativeUid': 0, 'controlGid': scope['stateGid']}
            with self.system_change_lock(lock_owner, LEGACY_STATE) as verify:
                review = self.review(request)['review']
                if (review is None or not review['canStop'] or reviewed != review['reviewSha256']
                        or self.legacy_context() != (scope, unit)):
                    raise RuntimeError('Review the original legacy gateway before stopping')
                intent = {'scope': scope, 'bundle': review['bundle'], 'enablement': unit['UnitFileState'],
                          'reviewSha256': reviewed, 'lock': verify(), 'bootId': self.boot_id()}
                record = {'schemaVersion': 1, 'operationId': operation, 'intent': intent}
                parent = os.open(self.store.directory.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
                self.store.write(RECORD, record, new=True)
                verify()
                if self.command('stop', [UNIT]):
                    scope, unit = self.legacy_context()
                    verify()
                    if scope == intent['scope'] and unit['ActiveState'] == 'inactive' and unit['MainPID'] == '0' \
                            and unit['UnitFileState'] == intent['enablement']:
                        record['stopReceipt'] = digest(intent)
                        self.store.write(RECORD, record)
                return self.legacy_view(record, scope, unit)

    def boot_id(self):
        return self.agent.identity(self.agent.setup.path('/proc/sys/kernel/random/boot_id').read_text().strip())

    def apply_bundle(self, operation, finish=False, request=None):
        self.agent.identity(operation)
        with self.store.locked():
            scope, unit = self.legacy_context()
            record = self.store.read(RECORD)
            status = self.legacy_view(record, scope, unit)
            if operation != status['operationId'] or not status['currentStopped']:
                raise RuntimeError('Original verified legacy maintenance stop required')
            if status['state'] != ('IMPORT_PENDING' if finish else 'STOPPED'):
                return status
            lock_owner = {'nativeUid': 0, 'controlGid': scope['stateGid']}
            with self.system_change_lock(lock_owner, LEGACY_STATE) as verify:
                if verify() != record['intent']['lock'] or self.legacy_context() != (scope, unit):
                    raise RuntimeError('Original stopped legacy scope changed')
                if finish:
                    self.agent.recover_local_import(status['importOperationId'])
                else:
                    if record['intent']['bootId'] != self.boot_id():
                        raise RuntimeError('Original legacy maintenance boot is required before first import')
                    original = record['intent']['bundle']
                    if ('csrSha256' in original) != (request is not None):
                        raise RuntimeError('Original legacy identity material type required')
                    reviewed = (self.agent.local_identity_bundle() if request is None else
                                self.agent.signed_legacy_certificate(request, apply=False))
                    if self.original_import(record) is not None or reviewed != original:
                        raise RuntimeError('The reviewed legacy bundle or original import state changed')
                    record['importIntent'] = original['bundleSha256']
                    self.store.write(RECORD, record)
                    if request is None:
                        self.agent.local_identity_bundle(record['importIntent'])
                    else:
                        self.agent.signed_legacy_certificate(request, apply=True)
                verify()
            return self.legacy_view(record, *self.legacy_context())

    def activate(self, operation):
        self.agent.identity(operation)
        with self.store.locked():
            scope, unit = self.legacy_context()
            record = self.store.read(RECORD)
            status = self.legacy_view(record, scope, unit)
            if operation != status['operationId']:
                raise RuntimeError('Original legacy maintenance ID required')
            if status['state'] != 'IMPORTED' or not status['currentStopped']:
                return status
            installed = self.agent.installed_legacy_certificate()
            if any(installed[key] != status['bundle'][key] for key in ('gatewayId', 'endpoint', 'fingerprint')):
                raise RuntimeError('Installed legacy identity differs from original bundle')
            binary = self.agent.protected(BINARY, modes=(0o755,), limit=128 * 1024 * 1024)
            if sha256(binary).hexdigest() != scope['binarySha256']:
                raise RuntimeError('Installed legacy binary differs from the original package')
            lock_owner = {'nativeUid': 0, 'controlGid': scope['stateGid']}
            with self.system_change_lock(lock_owner, LEGACY_STATE) as verify:
                if verify() != record['intent']['lock'] or self.legacy_context() != (scope, unit):
                    raise RuntimeError('Original stopped legacy scope changed')
            start = {'importOperationId': status['importOperationId'], 'stopReceiptSha256': record['stopReceipt']}
            record['activationIntent'] = start
            self.store.write(RECORD, record)
            if self.command('start', [UNIT]):
                scope, unit = self.legacy_context()
                if scope == record['intent']['scope'] and unit['ActiveState'] == 'active' and int(unit['MainPID']) > 0:
                    executable = self.agent.setup.root / 'proc' / unit['MainPID'] / 'exe'
                    try:
                        running_binary = executable.stat()
                    except (FileNotFoundError, PermissionError):
                        # Keep the durable activation intent when the process cannot be verified.
                        return self.legacy_view(record, scope, unit)
                    if os.path.samestat(running_binary, self.agent.setup.path(BINARY).stat()):
                        record['activationReceipt'] = digest(start)
                        self.store.write(RECORD, record)
            return self.legacy_view(record, scope, unit)

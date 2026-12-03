"""Durable stop, local authorization and explicit activation of the native gateway."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time

from agent_control import ENV
from host_control import HostControl

DIRECTORY = '/var/lib/yofc-gateway-maintenance'
NATIVE_STATE = '/var/lib/kura-management-agent-runtime'
SYSTEM_CHANGE_LOCK = 'system-change.lock'
MANAGED = ('kura-management-agent-enrollment.socket', 'kura-management-enrollment-reader.socket',
           'kura.service', 'kura-management-agent-v2.service')
SETTLED = {
    'network': {'COMMITTED', 'ROLLED_BACK'},
    'networkManager': {'SETTLED'},
    'nmOwnership': {'SETTLED'},
    'firewall': {'COMMITTED', 'ROLLED_BACK'},
    'ordinary-boot': {'BOOT_POLICY_COMMITTED', 'CANCELLED'},
    'system-control': {'COMPLETED', 'CANCELLED'},
    'recovery': {'SUCCEEDED', 'FAILED', 'COMPLETED_APPROVED_CHECKS', 'ORDINARY_ACTIVE_APPROVED_CHECKS',
                 'ORDINARY_CANCELLED'},
}
DOMAINS = frozenset(SETTLED) | {
    'sourceUpdate', 'peerAuthorization', 'materialAuthorization', 'switchAuthorization', 'transport',
    'retainedRemoval', 'enrollment', 'renewal', 'remoteSwitch', 'remoteRecovery', 'firewallBootRestore',
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class AgentMaintenance:
    def __init__(self, agent):
        self.agent = agent
        self.store = HostControl(agent.setup)
        self.store.directory = agent.setup.path(DIRECTORY)

    def scope(self, current):
        root = self.agent.setup.root.stat()
        machine = self.agent.protected('/etc/machine-id', modes=(0o444, 0o644), limit=64).decode().strip()
        if re.fullmatch('[0-9a-f]{32}', machine) is None:
            raise RuntimeError('Gateway machine identity is unavailable')
        boot = self.agent.setup.path('/proc/sys/kernel/random/boot_id').read_text().strip()
        return {'root': [root.st_dev, root.st_ino], 'machineSha256': digest(machine),
                'bootId': self.agent.identity(boot), 'initializationId': current['initializationId'],
                'sourceSha256': current['sourceManifestSha256']}

    def active(self):
        if not self.store.directory.exists():
            return None
        records = self.store.directory / 'operations'
        if not records.is_dir() or records.is_symlink():
            raise RuntimeError('Gateway maintenance records are unavailable')
        outstanding = [self.store.journal(path.stem) for path in records.glob('*.json')]
        outstanding = [record for record in outstanding if record.get('activationReceipt') is None]
        if len(outstanding) > 1:
            raise RuntimeError('More than one retained gateway maintenance operation')
        return next(iter(outstanding), None)

    @staticmethod
    def settled(review):
        counts = review['executions']
        transactions = review['transactions']
        return (review['remoteEnabled'] is False and counts is not None
                and all(not count or name in ('SUCCEEDED', 'FAILED', 'EXPIRED', 'ROLLED_BACK', 'CANCELLED')
                        for name, count in counts.items())
                and transactions.keys() == DOMAINS
                and all(state == 'ABSENT' or state in SETTLED.get(name, ())
                        for name, state in transactions.items()))

    @staticmethod
    def stopped(services):
        return all(row['state'] == 'inactive' and row['pid'] in (0, None)
                   and row['connections'] in (0, None) and not row['jobPending'] for row in services)

    @staticmethod
    def running_cohort(services):
        if any(row['jobPending'] or row['connections'] not in (0, None) or row['state'] not in ('active', 'inactive')
               or (row['pid'] is not None and (row['pid'] > 0) != (row['state'] == 'active'))
               or (row['unit'] not in MANAGED and row['state'] != 'inactive') for row in services):
            return None
        active = {row['unit'] for row in services if row['state'] == 'active'}
        return [name for name in MANAGED if name in active]

    def legal_main(self, services):
        main = next(row for row in services if row['unit'] == 'kura.service')
        if main['state'] != 'active':
            return main['state'] == 'inactive'
        proc = self.agent.setup.root / 'proc' / str(main['pid'])
        try:
            return (Path(os.readlink(proc / 'exe')).name == 'java'
                    and os.readlink(proc / 'fd/9') == '/run/kura-key-service/writers/lease.lock')
        except OSError:
            return False

    def observe(self, current):
        scope = self.scope(current)
        review = self.agent.maintenance_review()
        if review['initializationId'] != scope['initializationId'] or current != self.agent.overview():
            raise RuntimeError('Gateway state changed while reviewing maintenance')
        return review, digest({'scope': scope, 'review': review, 'services': current['services']}), scope

    @staticmethod
    def view(record, scope, services):
        if record is None:
            return None
        original = record['stopIntent']['scope']
        if {k: v for k, v in original.items() if k != 'bootId'} != {
                k: v for k, v in scope.items() if k != 'bootId'}:
            raise RuntimeError('Different gateway installation; retain the original maintenance')
        stop = record.get('stopReceipt')
        start = record.get('activationIntent')
        activated = record.get('activationReceipt')
        if (stop is not None and stop != {'intentSha256': digest(record['stopIntent']), 'returnCode': 0}
                or activated is not None and (start is None or stop is None
                    or activated != {'intentSha256': digest(start), 'returnCode': 0})):
            raise RuntimeError('Gateway maintenance receipt differs from its original intent')
        state = 'ACTIVATED' if activated else 'UNKNOWN' if start or not stop else 'STOPPED'
        current_stopped = scope == original and AgentMaintenance.stopped(services)
        return {'operationId': record['operationId'], 'initializationId': original['initializationId'],
                'state': state, 'currentStopped': current_stopped,
                'canVerifyStop': stop is None and start is None and current_stopped
                and record.get('stopEvidence') is not None,
                'canVerifyActivation': state == 'UNKNOWN' and scope == original and stop is not None
                and start is not None and record.get('activationEvidence') is not None,
                'authorizationId': record.get('authorizationId')}

    def review(self):
        current = self.agent.overview()
        review, fingerprint, scope = self.observe(current)
        active = self.view(self.active(), scope, current['services'])
        can_stop = (active is None and current['readiness'] == 'READY' and self.settled(review)
                    and bool(self.running_cohort(current['services'])) and self.legal_main(current['services']))
        if can_stop:
            try:
                with self.system_change_lock(current):
                    pass
            except (OSError, RuntimeError):
                can_stop = False
        return {'review': review, 'reviewSha256': fingerprint, 'active': active, 'canStop': can_stop}

    def status(self, operation=None, initialization=None):
        current = self.agent.overview()
        if initialization is not None and current['initializationId'] != self.agent.identity(initialization):
            raise RuntimeError('Different gateway installation')
        record = self.store.journal(operation) if operation is not None else self.active()
        return self.view(record, self.scope(current), current['services'])

    @contextmanager
    def system_change_lock(self, current, state_path=NATIVE_STATE):
        """Exclude native writers while allowing the paired read-only inspector."""
        owner = current['nativeUid'], current['controlGid']
        path = self.agent.setup.path(state_path)
        directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            state = os.fstat(directory)
            if (state.st_uid, state.st_gid) != owner or stat.S_IMODE(state.st_mode) != 0o700:
                raise RuntimeError('Original native state directory is unavailable')
            fd = os.open(SYSTEM_CHANGE_LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
                         | os.O_NONBLOCK, dir_fd=directory)
            try:
                original = os.fstat(fd)
                if (not stat.S_ISREG(original.st_mode) or (original.st_uid, original.st_gid) != owner
                        or stat.S_IMODE(original.st_mode) != 0o600 or original.st_nlink != 1 or original.st_size != 0):
                    raise RuntimeError('Original native system change lock is unavailable')
                try:
                    fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise RuntimeError('A native system change is executing; review before stopping') from None

                def verify():
                    live = os.stat(SYSTEM_CHANGE_LOCK, dir_fd=directory, follow_symlinks=False)
                    if (not os.path.samestat(state, path.lstat()) or not os.path.samestat(original, live)
                            or (live.st_uid, live.st_gid, live.st_mode, live.st_nlink, live.st_size)
                            != (original.st_uid, original.st_gid, original.st_mode, original.st_nlink, original.st_size)):
                        raise RuntimeError('Original native system change lock changed')
                    return {'device': original.st_dev, 'inode': original.st_ino}

                verify()
                yield verify
            finally:
                os.close(fd)
        finally:
            os.close(directory)

    def command(self, action, units):
        result = self.agent.setup.run(['/usr/bin/systemctl', '--no-ask-password', '--job-mode=fail', action, *units],
                                      env=ENV, capture_output=True, timeout=75)
        return result.returncode == 0

    def stop(self, operation, initialization, reviewed):
        self.agent.identity(operation)
        self.agent.identity(initialization)
        if not isinstance(reviewed, str) or re.fullmatch('[a-f0-9]{64}', reviewed) is None:
            raise RuntimeError('Reviewed gateway state digest required')
        with self.store.locked():
            current = self.agent.overview()
            if current['initializationId'] != initialization:
                raise RuntimeError('Different gateway installation')
            record = self.store.read('operations/' + operation + '.json', optional=True)
            if record is not None:
                if record['stopIntent']['reviewSha256'] != reviewed:
                    raise RuntimeError('Original maintenance review differs')
                return self.status(operation, initialization)
            if self.active() is not None:
                raise RuntimeError('Resolve the original gateway maintenance by its own ID')
            with self.system_change_lock(current) as verify_lock:
                review, fingerprint, scope = self.observe(current)
                units = self.running_cohort(current['services'])
                if (current['readiness'] != 'READY' or not units or not self.settled(review)
                        or reviewed != fingerprint or not self.legal_main(current['services'])):
                    raise RuntimeError('Gateway state changed or is unsettled; review before stopping')
                intent = {'scope': scope, 'reviewSha256': fingerprint, 'units': units,
                          'systemChangeLock': verify_lock()}
                record = {'schemaVersion': 1, 'operationId': operation, 'stopIntent': intent}
                # Anchor the maintenance store before publishing the first intent.
                parent = os.open(self.store.directory.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
                self.store.save(record, new=True)
                verify_lock()
                if self.command('stop', units):
                    after = self.agent.overview()
                    checked, _, after_scope = self.observe(after)
                    verify_lock()
                    if self.stopped(after['services']) and checked == review and scope == after_scope:
                        receipt = {'intentSha256': digest(intent), 'returnCode': 0}
                        identities = self.stopped_units(units)
                        if identities is not None:
                            record['stopEvidence'] = {**receipt, 'reviewSha256': digest(review), 'units': identities}
                            self.store.save(record)
                        record['stopReceipt'] = receipt
                        self.store.save(record)
            return self.status(operation, initialization)

    def verify_stop(self, operation, initialization):
        with self.store.locked():
            observed = self.status(operation, initialization)
            record = self.store.journal(operation)
            if record.get('stopReceipt') is not None:
                return observed
            if not observed['canVerifyStop']:
                raise RuntimeError('Original verified stop evidence is required')
            intent = record['stopIntent']
            units = intent['units']
            if not units or units != [name for name in MANAGED if name in units]:
                raise RuntimeError('Original stop units differ')
            current = self.agent.overview()
            with self.system_change_lock(current) as verify_lock:
                review, _, scope = self.observe(current)
                if (scope != intent['scope'] or verify_lock() != intent['systemChangeLock']
                        or not self.stopped(current['services']) or not self.settled(review)):
                    raise RuntimeError('The original stop is no longer observable')
                identities = self.stopped_units(units)
                receipt = {'intentSha256': digest(intent), 'returnCode': 0}
                if (identities is None or record['stopEvidence'] != {
                        **receipt, 'reviewSha256': digest(review), 'units': identities
                        } or current != self.agent.overview() or verify_lock() != intent['systemChangeLock']):
                    raise RuntimeError('The stopped services differ from the original verified stop')
                record['stopReceipt'] = receipt
                self.store.save(record)
            return self.status(operation, initialization)

    def require_stopped(self, operation, initialization, current):
        if current['initializationId'] != self.agent.identity(initialization):
            raise RuntimeError('Different gateway installation')
        record = self.active()
        if record is None or record['operationId'] != self.agent.identity(operation):
            raise RuntimeError('Original gateway maintenance required')
        view = self.view(record, self.scope(current), current['services'])
        if view['state'] != 'STOPPED' or not view['currentStopped']:
            raise RuntimeError('An original verified stop receipt and inactive units are required')
        return record

    def authorize(self, action, operation, initialization, maintenance):
        self.agent.identity(operation)
        with self.store.locked():
            current = self.agent.overview()
            record = self.require_stopped(maintenance, initialization, current)
            original = record.get('authorizationId')
            if original is not None or action == 'complete':
                if original != operation:
                    raise RuntimeError('Retain the original local authorization ID')
                selected = 'complete' if action == 'complete' and current['permission'] == 'PENDING' else 'status'
                return self.agent.request(selected, operation, initialization)
            if current['permission'] != 'NONE' or current['readiness'] != 'READY':
                raise RuntimeError('An ungranted, ready native profile is required')
            record['authorizationId'] = operation
            self.store.save(record)
            return self.agent.request('authorize', operation, initialization)

    def activate(self, operation, initialization):
        with self.store.locked():
            observed = self.status(operation, initialization)
            if observed['state'] != 'STOPPED':
                return observed
            current = self.agent.overview()
            record = self.require_stopped(operation, initialization, current)
            review, _, scope = self.observe(current)
            if current['readiness'] != 'READY' or not self.settled(review):
                raise RuntimeError('Gateway must be ready and settled before explicit activation')
            if observed['authorizationId'] is not None:
                outcome = self.agent.request('status', observed['authorizationId'], initialization)
                if outcome['state'] != 'APPLIED' or current['permission'] != 'GRANTED':
                    raise RuntimeError('Verify the original authorization before activation')
            units = record['stopIntent']['units']
            if not units or units != [name for name in MANAGED if name in units]:
                raise RuntimeError('Original activation units differ')
            intent = {'bootId': scope['bootId'], 'units': units,
                      'stopReceiptSha256': digest(record['stopReceipt'])}
            record['activationIntent'] = intent
            self.store.save(record)
            if self.command('start', units):
                for _ in range(30):
                    after = self.agent.overview()
                    if self.running_cohort(after['services']) == units and self.legal_main(after['services']):
                        break
                    time.sleep(0.5)
                else:
                    return self.status(operation, initialization)
                checked, _, after_scope = self.observe(after)
                if after['readiness'] == 'READY' and checked == review and after_scope == scope:
                    identities = self.activation_units(after['services'], units)
                    if identities is not None:
                        record['activationEvidence'] = {'intentSha256': digest(intent), 'returnCode': 0,
                                                        'reviewSha256': digest(review), 'units': identities}
                        self.store.save(record)
                    record['activationReceipt'] = {'intentSha256': digest(intent), 'returnCode': 0}
                    self.store.save(record)
            return self.status(operation, initialization)

    def unit_observations(self, units, properties):
        try:
            result = self.agent.setup.systemctl(
                'show', *units, '--property=Id,ActiveState,Job,' + properties)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            return None
        if result is None:
            return None
        observations = {}
        for block in result.stdout.strip().split('\n\n'):
            fields = dict(line.split('=', 1) for line in block.splitlines() if '=' in line)
            name = fields.get('Id')
            if name in observations or fields.get('Job') != '':
                return None
            observations[name] = fields
        return observations if observations.keys() == set(units) else None

    def stopped_units(self, units):
        """Distinguish this completed stop from a later stop of the same services."""
        observed = self.unit_observations(units, 'InactiveEnterTimestampMonotonic,UnitFileState,MainPID,NConnections')
        if observed is None:
            return None
        identities = {}
        for name, fields in observed.items():
            timestamp = fields.get('InactiveEnterTimestampMonotonic', '')
            enablement = fields.get('UnitFileState', '')
            counter = 'NConnections' if name.endswith('.socket') else 'MainPID'
            if (fields.get('ActiveState') != 'inactive' or fields.get(counter) != '0'
                    or not re.fullmatch('[1-9][0-9]*', timestamp) or not enablement):
                return None
            identities[name] = {'inactiveSince': timestamp, 'enablement': enablement}
        return identities

    def activation_units(self, services, units):
        """Bind the verified start to actual systemd and process generations."""
        expected = {row['unit']: row['pid'] for row in services if row['unit'] in units}
        observed = self.unit_observations(units, 'MainPID,InvocationID,ActiveEnterTimestampMonotonic')
        if observed is None or observed.keys() != expected.keys():
            return None
        identities = {}
        try:
            for name, fields in observed.items():
                if fields.get('ActiveState') != 'active':
                    return None
                timestamp = fields.get('ActiveEnterTimestampMonotonic', '')
                invocation = fields.get('InvocationID', '')
                pid = expected[name]
                if not re.fullmatch('[1-9][0-9]*', timestamp):
                    return None
                if invocation and (not re.fullmatch('[a-f0-9]{32}', invocation) or int(invocation, 16) == 0):
                    return None
                entry = {'activeSince': timestamp, 'invocationId': invocation}
                if pid is not None:
                    if pid <= 1 or not invocation or fields.get('MainPID') != str(pid):
                        return None
                    process = self.agent.setup.path('/proc/' + str(pid))
                    _, separator, process_fields = (process / 'stat').read_text().rpartition(') ')
                    ticks = process_fields.split()[19] if separator and len(process_fields.split()) > 19 else ''
                    if not re.fullmatch('[1-9][0-9]*', ticks):
                        return None
                    binary = (process / 'exe').stat()
                    if name == 'kura-management-agent-v2.service':
                        installed = self.agent.setup.path('/usr/bin/yofc-management-agent').stat()
                        if not os.path.samestat(binary, installed):
                            return None
                    entry.update(pid=pid, startTicks=ticks, executable=[binary.st_dev, binary.st_ino])
                identities[name] = entry
        except OSError:
            return None
        return identities

    def verify_activation(self, operation, initialization):
        with self.store.locked():
            observed = self.status(operation, initialization)
            if observed['state'] == 'ACTIVATED':
                return observed
            if not observed['canVerifyActivation']:
                raise RuntimeError('Original verified activation evidence is required')
            record = self.store.journal(operation)
            current = self.agent.overview()
            review, _, scope = self.observe(current)
            intent = record['activationIntent']
            units = record['stopIntent']['units']
            if (scope != record['stopIntent']['scope'] or current['readiness'] != 'READY'
                    or intent != {'bootId': scope['bootId'], 'units': units,
                                  'stopReceiptSha256': digest(record['stopReceipt'])}
                    or not self.settled(review) or self.running_cohort(current['services']) != units
                    or not self.legal_main(current['services'])):
                raise RuntimeError('The original activation is no longer observable')
            identities = self.activation_units(current['services'], units)
            receipt = {'intentSha256': digest(intent), 'returnCode': 0}
            if (identities is None or record['activationEvidence'] != {
                    **receipt, 'reviewSha256': digest(review), 'units': identities
                    } or current != self.agent.overview()):
                raise RuntimeError('The running services differ from the original verified activation')
            record['activationReceipt'] = receipt
            self.store.save(record)
            return self.status(operation, initialization)

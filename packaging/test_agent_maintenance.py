"""Gateway stop admission, original-ID continuity and receipt-loss regressions."""
import fcntl
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid

from agent_control import AgentControl, UNITS
from agent_maintenance import AgentMaintenance, DOMAINS, MANAGED, NATIVE_STATE, SYSTEM_CHANGE_LOCK
from setup import Setup


@unittest.skipUnless(os.geteuid() == 0, 'Root-owned durable records required')
class AgentMaintenanceTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.agent = AgentControl(Setup(Path(root.name)))
        (self.agent.setup.root / 'var/lib').mkdir(parents=True)
        state = self.agent.setup.path(NATIVE_STATE)
        state.mkdir(mode=0o700)
        self.lock = state / SYSTEM_CHANGE_LOCK
        self.lock.touch(mode=0o600)
        self.maintenance = AgentMaintenance(self.agent)
        self.initialization = str(uuid.uuid4())
        self.operation = str(uuid.uuid4())
        self.permissions = 'NONE'
        self.active = set(MANAGED)
        self.review = {'schemaVersion': 1, 'initializationId': self.initialization,
                       'remoteEnabled': False, 'identity': None, 'executions': {},
                       'transactions': dict.fromkeys(DOMAINS, 'ABSENT')}
        self.scope = {'root': [1, 2], 'machineSha256': 'a' * 64, 'bootId': str(uuid.uuid4()),
                      'initializationId': self.initialization, 'sourceSha256': 'b' * 64}
        for item, method, args in [
                (self.agent, 'overview', {'side_effect': self.overview}),
                (self.agent, 'maintenance_review', {'side_effect': lambda: self.review.copy()}),
                (self.maintenance, 'scope', {'side_effect': lambda _: self.scope.copy()}),
                (self.maintenance, 'legal_main', {'return_value': True})]:
            mocked = patch.object(item, method, **args)
            mocked.start()
            self.addCleanup(mocked.stop)
        self.command = Mock(side_effect=self.dispatch)
        self.maintenance.command = self.command

    def overview(self):
        return {'initializationId': self.initialization, 'sourceManifestSha256': 'b' * 64,
                'nativeUid': os.getuid(), 'controlGid': os.getgid(),
                'readiness': 'READY', 'permission': self.permissions, 'services': [{
                    'unit': unit, 'state': 'active' if unit in self.active else 'inactive',
                    'pid': None if unit.endswith('.socket') else 12 if unit in self.active else 0,
                    'connections': 0 if unit.endswith('.socket') else None, 'jobPending': False
                } for unit in UNITS]}

    def dispatch(self, action, units):
        record = self.maintenance.store.journal(self.operation)
        self.assertEqual(units, list(MANAGED))
        if action == 'stop':
            self.assertNotIn('stopReceipt', record)
            self.assertEqual(record['stopIntent']['scope'], self.scope)
            info = self.lock.stat()
            self.assertEqual(record['stopIntent']['systemChangeLock'], {'device': info.st_dev, 'inode': info.st_ino})
            with self.lock.open('rb') as writer:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(writer, fcntl.LOCK_SH | fcntl.LOCK_NB)
            self.active.clear()
        else:
            self.assertNotIn('activationReceipt', record)
            self.assertIn('activationIntent', record)
            self.active.update(units)
        return True

    def stop(self):
        reviewed = self.maintenance.review()
        self.assertTrue(reviewed['canStop'])
        return self.maintenance.stop(self.operation, self.initialization, reviewed['reviewSha256'])

    def test_fixed_stop_and_separate_activation_use_durable_original_intents(self):
        result = self.stop()
        self.assertEqual(result['state'], 'STOPPED')
        self.assertTrue(result['currentStopped'])
        self.assertEqual(self.maintenance.status(), result)
        self.assertEqual(self.command.call_count, 1)
        result = self.maintenance.activate(self.operation, self.initialization)
        self.assertEqual(result['state'], 'ACTIVATED')
        self.assertIsNone(self.maintenance.status())
        self.assertEqual(self.maintenance.status(self.operation, self.initialization), result)
        self.assertEqual(self.maintenance.activate(self.operation, self.initialization), result)
        self.assertEqual(self.command.call_count, 2)
        with self.lock.open('rb') as writer:
            fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_lost_activation_receipt_uses_only_the_original_observed_processes(self):
        self.stop()
        saved = self.maintenance.store.save
        units = {unit: {'activeSince': '42'} for unit in MANAGED}

        def lose_receipt(record, new=False):
            if 'activationReceipt' in record:
                raise OSError('Lost final receipt')
            saved(record, new)

        with patch.object(self.maintenance, 'activation_units', return_value=units) as identity:
            with patch.object(self.maintenance.store, 'save', side_effect=lose_receipt):
                with self.assertRaisesRegex(OSError, 'Lost final receipt'):
                    self.maintenance.activate(self.operation, self.initialization)
            retained = self.maintenance.store.journal(self.operation)
            observed = self.maintenance.status(self.operation, self.initialization)
            self.assertEqual('UNKNOWN', observed['state'])
            self.assertTrue(observed['canVerifyActivation'])
            self.assertEqual(observed, self.maintenance.activate(self.operation, self.initialization))
            with patch.dict(self.scope, {'bootId': str(uuid.uuid4())}):
                with self.assertRaisesRegex(RuntimeError, 'Original verified activation evidence'):
                    self.maintenance.verify_activation(self.operation, self.initialization)
            identity.return_value = dict(units, **{'kura.service': {'activeSince': '43'}})
            with self.assertRaisesRegex(RuntimeError, 'running services differ'):
                self.maintenance.verify_activation(self.operation, self.initialization)
            self.assertEqual(retained, self.maintenance.store.journal(self.operation))
            identity.return_value = units
            result = self.maintenance.verify_activation(self.operation, self.initialization)
            self.assertEqual('ACTIVATED', result['state'])
            self.assertFalse(result['canVerifyActivation'])
            self.assertEqual(result, self.maintenance.verify_activation(self.operation, self.initialization))
            self.assertEqual(2, self.command.call_count)

    def test_lost_stop_receipt_cannot_be_inferred_from_stopped_units_or_resubmitted(self):
        fingerprint = self.maintenance.review()['reviewSha256']
        def interrupted(action, units):
            self.dispatch(action, units)
            raise OSError('Reply lost after systemctl')
        self.command.side_effect = interrupted
        with self.assertRaises(OSError):
            self.maintenance.stop(self.operation, self.initialization, fingerprint)
        original = self.maintenance.status(self.operation, self.initialization)
        self.assertEqual(original['state'], 'UNKNOWN')
        self.assertTrue(original['currentStopped'])
        self.assertEqual(self.maintenance.stop(self.operation, self.initialization, fingerprint), original)
        self.assertEqual(self.maintenance.activate(self.operation, self.initialization), original)
        with self.assertRaisesRegex(RuntimeError, 'original gateway maintenance'):
            self.maintenance.stop(str(uuid.uuid4()), self.initialization, fingerprint)
        with self.assertRaisesRegex(RuntimeError, 'original verified stop receipt'):
            self.maintenance.authorize('authorize', str(uuid.uuid4()), self.initialization, self.operation)
        with self.assertRaisesRegex(RuntimeError, 'Original verified stop evidence'):
            self.maintenance.verify_stop(self.operation, self.initialization)
        with self.assertRaisesRegex(RuntimeError, 'Original verified activation evidence'):
            self.maintenance.verify_activation(self.operation, self.initialization)
        self.command.assert_called_once()

    def test_lost_stop_receipt_uses_the_original_inactive_service_generations(self):
        saved = self.maintenance.store.save
        units = {unit: {'inactiveSince': '42', 'enablement': 'enabled'} for unit in MANAGED}

        def lose_receipt(record, new=False):
            if 'stopReceipt' in record:
                raise OSError('Lost final stop receipt')
            saved(record, new)

        with patch.object(self.maintenance, 'stopped_units', return_value=units) as identity:
            with patch.object(self.maintenance.store, 'save', side_effect=lose_receipt):
                with self.assertRaisesRegex(OSError, 'Lost final stop receipt'):
                    self.stop()
            original = self.maintenance.store.journal(self.operation)
            unknown = self.maintenance.status(self.operation, self.initialization)
            self.assertEqual('UNKNOWN', unknown['state'])
            self.assertTrue(unknown['canVerifyStop'])
            self.assertFalse(unknown['canVerifyActivation'])
            with patch.dict(self.scope, {'bootId': str(uuid.uuid4())}):
                with self.assertRaisesRegex(RuntimeError, 'Original verified stop evidence'):
                    self.maintenance.verify_stop(self.operation, self.initialization)
            changed = {**units, 'kura.service': {'inactiveSince': '43', 'enablement': 'enabled'}}
            identity.return_value = changed
            with self.assertRaisesRegex(RuntimeError, 'differ from the original verified stop'):
                self.maintenance.verify_stop(self.operation, self.initialization)
            self.assertEqual(original, self.maintenance.store.journal(self.operation))
            identity.return_value = units
            result = self.maintenance.verify_stop(self.operation, self.initialization)
            self.assertEqual('STOPPED', result['state'])
            self.assertFalse(result['canVerifyStop'])
            self.assertEqual(result, self.maintenance.verify_stop(self.operation, self.initialization))
            self.command.assert_called_once()
            self.assertEqual('ACTIVATED', self.maintenance.activate(self.operation, self.initialization)['state'])

    def test_changed_review_running_execution_and_remote_channel_refuse_before_intent(self):
        fingerprint = self.maintenance.review()['reviewSha256']
        for key, new in [('remoteEnabled', True), ('executions', {'RUNNING': 1}), ('executions', {'UNKNOWN': 1}),
                         ('transactions', dict(self.review['transactions'], network='WAIT_CONFIRM')),
                         ('transactions', dict(self.review['transactions'], networkManager='PENDING')),
                         ('transactions', dict(self.review['transactions'], nmOwnership='UNVERIFIED'))]:
            with self.subTest(key=key, value=new), patch.dict(self.review, {key: new}):
                self.assertFalse(self.maintenance.review()['canStop'])
                with self.assertRaisesRegex(RuntimeError, 'changed or is unsettled'):
                    self.maintenance.stop(self.operation, self.initialization, fingerprint)
        self.assertIsNone(self.maintenance.status())
        self.command.assert_not_called()

    def test_existing_native_writer_blocks_stop_before_original_intent(self):
        fingerprint = self.maintenance.review()['reviewSha256']
        with self.lock.open('rb') as writer:
            fcntl.flock(writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertFalse(self.maintenance.review()['canStop'])
            with self.assertRaisesRegex(RuntimeError, 'native system change is executing'):
                self.maintenance.stop(self.operation, self.initialization, fingerprint)
        self.assertIsNone(self.maintenance.status())
        self.command.assert_not_called()

    def test_replaced_native_lock_refuses_before_original_intent(self):
        fingerprint = self.maintenance.review()['reviewSha256']
        observe = self.maintenance.observe

        def replace_lock(current):
            self.lock.rename(self.lock.with_name('held'))
            self.lock.touch(mode=0o600)
            return observe(current)

        with patch.object(self.maintenance, 'observe', side_effect=replace_lock):
            with self.assertRaisesRegex(RuntimeError, 'system change lock changed'):
                self.maintenance.stop(self.operation, self.initialization, fingerprint)
        self.assertIsNone(self.maintenance.status())
        self.command.assert_not_called()

    def test_material_requires_original_stop_and_activation_checks_original_grant(self):
        grant = str(uuid.uuid4())
        with patch.object(self.agent, 'request') as request:
            with self.assertRaisesRegex(RuntimeError, 'Original gateway maintenance required'):
                self.maintenance.authorize('authorize', grant, self.initialization, self.operation)
            request.assert_not_called()
            self.stop()
            request.return_value = {'state': 'UNKNOWN'}
            self.maintenance.authorize('authorize', grant, self.initialization, self.operation)
            self.assertEqual(self.maintenance.status()['authorizationId'], grant)
            with self.assertRaisesRegex(RuntimeError, 'Verify the original authorization'):
                self.maintenance.activate(self.operation, self.initialization)
            self.assertEqual(self.command.call_count, 1)
            self.permissions = 'GRANTED'
            request.return_value = {'state': 'APPLIED'}
            self.assertEqual(self.maintenance.activate(self.operation, self.initialization)['state'], 'ACTIVATED')

    def test_boot_change_preserves_stop_receipt_and_fences_start_and_material(self):
        self.stop()
        self.scope['bootId'] = str(uuid.uuid4())
        outcome = self.maintenance.status(self.operation, self.initialization)
        self.assertEqual(outcome['state'], 'STOPPED')
        self.assertFalse(outcome['currentStopped'])
        with self.assertRaisesRegex(RuntimeError, 'original verified stop receipt'):
            self.maintenance.activate(self.operation, self.initialization)
        with self.assertRaisesRegex(RuntimeError, 'Different gateway installation'):
            self.maintenance.status(self.operation, str(uuid.uuid4()))
        self.command.assert_called_once()

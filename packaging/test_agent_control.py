"""Host bridge contracts; synthetic Root fixtures are not installed-host proof."""
import copy
from contextlib import nullcontext, redirect_stdout
import hashlib
import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid
import agent_control as module
from agent_control import AgentControl,FILES,SHARE,UNITS
from agent_maintenance import digest
from legacy_bundle_maintenance import LegacyBundleMaintenance
from setup import Setup


class LegacyBundleTests(unittest.TestCase):
    def test_unverifiable_running_binary_returns_original_unknown_without_restart(self):
        for failure in (PermissionError, FileNotFoundError):
            with self.subTest(error=failure.__name__):
                self.check_unverifiable_running_binary(failure)

    def check_unverifiable_running_binary(self, failure):
        control = Mock(wraps=AgentControl())
        control.setup = AgentControl().setup
        maintenance = LegacyBundleMaintenance(control)
        maintenance.store = Mock()
        maintenance.store.locked.return_value = nullcontext()
        operation, import_id = (str(uuid.uuid4()) for _ in range(2))
        bundle = dict(gatewayId='gw', endpoint='https://center', fingerprint='1'*64,
                      bundleSha256='2'*64)
        binary = b'original Agent'
        scope = {'binarySha256': hashlib.sha256(binary).hexdigest(), 'stateGid': 17}
        lock = {'device': 7, 'inode': 41}
        unit = dict(UnitFileState='enabled', ActiveState='inactive', MainPID='0')
        intent = dict(scope=scope, bundle=bundle, enablement='enabled', lock=lock)
        record = dict(schemaVersion=1, operationId=operation, intent=intent,
                      stopReceipt=digest(intent), importIntent=bundle['bundleSha256'])
        maintenance.store.read.side_effect = lambda *_, **__: copy.deepcopy(record)
        maintenance.store.write.side_effect = lambda _, value: record.update(copy.deepcopy(value))
        control.protected.return_value = binary
        control.installed_legacy_certificate.return_value = bundle

        def start(action, units):
            self.assertEqual(record['activationIntent']['importOperationId'], import_id)
            unit.update(ActiveState='active', MainPID='123')
            return True

        with patch.object(maintenance, 'legacy_context', side_effect=lambda: (scope, unit.copy())), \
                patch.object(maintenance, 'original_import', return_value={
                    'state': 'COMPLETE', 'operationId': import_id}), \
                patch.object(maintenance, 'system_change_lock', return_value=nullcontext(lambda: lock)), \
                patch.object(maintenance, 'command', side_effect=start) as command, \
                patch.object(Path, 'stat', side_effect=failure):
            result = maintenance.activate(operation)
            self.assertEqual(result, dict(state='UNKNOWN', operationId=operation, currentStopped=False,
                                          bundle=bundle, importOperationId=import_id))
            self.assertNotIn('activationReceipt', record)
            self.assertEqual(maintenance.observe(), result)
            self.assertEqual(maintenance.activate(operation), result)
            command.assert_called_once_with('start', ['kura-management-agent.service'])

    def test_indeterminate_managed_import_keeps_the_original_stop_and_is_not_dispatched_again(self):
        control = Mock(wraps=AgentControl())
        control.setup = AgentControl().setup
        maintenance = LegacyBundleMaintenance(control)
        maintenance.store = Mock()
        maintenance.store.locked.return_value = nullcontext()
        operation, boot = (str(uuid.uuid4()) for _ in range(2))
        bundle = dict(gatewayId='gw', endpoint='https://center', fingerprint='1'*64,
                      caFingerprint='2'*64, bundleSha256='3'*64)
        scope = {'stateGid': 17}
        unit = dict(UnitFileState='enabled', ActiveState='inactive', MainPID='0')
        lock = {'device': 7, 'inode': 41}
        intent = dict(scope=scope, bundle=bundle, enablement='enabled', bootId=boot, lock=lock)
        record = dict(schemaVersion=1, operationId=operation, intent=intent, stopReceipt=digest(intent))
        maintenance.store.read.side_effect = lambda *_: copy.deepcopy(record)
        maintenance.store.write.side_effect = lambda _, value: record.update(copy.deepcopy(value))

        def lose_reply(expected=None):
            if expected is None:
                return bundle
            self.assertEqual(record['importIntent'], expected)
            raise TimeoutError('lost original agent response')

        control.local_identity_bundle.side_effect = lose_reply
        with patch.object(maintenance, 'legacy_context', return_value=(scope, unit)), \
                patch.object(maintenance, 'original_import', return_value=None), \
                patch.object(maintenance, 'boot_id', return_value=boot), \
                patch.object(maintenance, 'system_change_lock', side_effect=lambda *args: nullcontext(lambda: lock)):
            with self.assertRaisesRegex(RuntimeError, 'Original verified'):
                maintenance.apply_bundle(str(uuid.uuid4()))
            with self.assertRaisesRegex(TimeoutError, 'lost original agent response'):
                maintenance.apply_bundle(operation)
            self.assertEqual(maintenance.apply_bundle(operation)['state'], 'UNKNOWN')
            self.assertEqual(control.local_identity_bundle.call_count, 2)

    def test_installer_dispatches_inspection_and_fixed_operation(self):
        import installer
        operation = str(uuid.uuid4())
        with patch.object(installer.os, 'geteuid', return_value=0), patch.object(installer, 'verify_installer_payload'), \
                patch.object(installer, 'AgentControl') as bridge, \
                patch.object(installer, 'LegacyBundleMaintenance') as maintenance, redirect_stdout(io.StringIO()):
            bridge.return_value.recover_local_import.return_value = {}
            maintenance.return_value.store.read.return_value = None
            for action, args, expected in [('agent-bundle-inspect', [], None),
                                          ('agent-bundle-finish', ['--operation', operation], operation)]:
                with patch.object(sys, 'argv', ['installer.py', action, *args]):
                    installer.main()
                bridge.return_value.recover_local_import.assert_called_with(expected)

    def test_apply_verifies_installed_identity_and_review_digest(self):
        control = AgentControl()
        public = dict(gatewayId='gw', endpoint='https://center', fingerprint='1'*64,
                      caFingerprint='2'*64, bundleSha256='3'*64)
        result = subprocess.CompletedProcess([], 0, json.dumps(public).encode())
        with patch.object(control, 'protected', return_value=b'kura-management-agent-v1\n'), \
                patch.object(module.subprocess, 'run', return_value=result) as run, \
                patch.object(control, 'installed_legacy_certificate', return_value=public) as installed:
            self.assertEqual(control.local_identity_bundle(), public)
            installed.assert_not_called()
            self.assertEqual(control.local_identity_bundle(public['bundleSha256']), public)
            self.assertEqual(run.call_args.args[0], ['/usr/sbin/kura-agent-setup','import-local-bundle',
                                                     '--expected-sha256',public['bundleSha256']])
            installed.return_value = dict(public, gatewayId='other')
            with self.assertRaisesRegex(RuntimeError, 'differs'):
                control.local_identity_bundle(public['bundleSha256'])


class NativeTransportBridgeTests(unittest.TestCase):
    def test_explicit_new_hostname_keeps_the_same_review_on_tls_rejection(self):
        control=AgentControl()
        initialization,previous,operation=(str(uuid.uuid4()) for _ in range(3))
        target='https://new.example.invalid:18444'
        current=dict(initializationId=initialization,requestId=previous,state='CONFIGURED',allStopped=True,
                     originalEndpoint='https://center.example.invalid:18444',endpoint='https://center.example.invalid:18444')
        with patch.object(control,'inspect_transport',return_value=current), \
                patch.object(control,'invoke',return_value={'schemaVersion':1,'requestId':operation,'state':'REJECTED',
                    'reason':'TLS_AUTHORITY_UNVERIFIED','replayed':False}) as invoke:
            result=control.transport_request('configure',operation,initialization,previous=previous,endpoint=target)
            invoke.assert_called_once_with('configure-native-transport-endpoint','--request-id',operation,
                '--initialization-id',initialization,'--endpoint',target,'--previous-request-id',previous)
            self.assertEqual(result,dict(current,rejectedRequestId=operation,rejection='TLS_AUTHORITY_UNVERIFIED'))

    def test_replacement_preserves_reviewed_predecessor_and_allows_registered_port(self):
        control=AgentControl()
        initialization,previous,operation=(str(uuid.uuid4()) for _ in range(3))
        current=dict(initializationId=initialization,requestId=previous,state='CONFIGURED',allStopped=True,
                     originalEndpoint='https://center.invalid:18444',endpoint='https://center.invalid:28444')
        updated=dict(current,requestId=operation,endpoint=current['originalEndpoint'])
        with patch.object(control,'inspect_transport',return_value=current),patch.object(control,'invoke') as invoke:
            for stale in (None,str(uuid.uuid4())):
                with self.assertRaisesRegex(RuntimeError,'Reviewed current transport'):
                    control.transport_request('configure',operation,initialization,18444,stale)
            invoke.assert_not_called()
        with patch.object(control,'inspect_transport',side_effect=[current,updated]), \
                patch.object(control,'invoke',return_value={'state':'APPLIED','requestId':operation}) as invoke:
            self.assertEqual(control.transport_request('configure',operation,initialization,18444,previous),updated)
            invoke.assert_called_once_with('configure-native-transport-endpoint','--request-id',operation,
                '--initialization-id',initialization,'--endpoint','https://center.invalid:18444','--previous-request-id',previous)

    def test_paired_host_daemon_only_receives_the_new_port_for_original_ipv6_host(self):
        control = AgentControl()
        initialization, operation = (str(uuid.uuid4()) for _ in range(2))
        current = dict(initializationId=initialization, requestId=None, state='UNCONFIGURED',
                       originalEndpoint='https://[2001:db8::7]', endpoint='https://[2001:db8::7]',
                       allStopped=True)
        next_view = dict(current, requestId=operation, state='CONFIGURED',
                         endpoint='https://[2001:db8::7]:19444')
        with patch.object(control, 'inspect_transport', side_effect=[current, next_view]), \
                patch.object(control, 'invoke', return_value={'state':'APPLIED','requestId':operation}) as invoke:
            self.assertEqual(control.transport_request('configure',operation,initialization,19444),next_view)
            invoke.assert_called_once_with('configure-native-transport-endpoint','--request-id',operation,
                '--initialization-id',initialization,'--endpoint','https://[2001:db8::7]:19444')
        with patch.object(control, 'inspect_transport', return_value=dict(current,allStopped=False)), \
                patch.object(control, 'invoke') as invoke:
            with self.assertRaisesRegex(RuntimeError, 'stopped original services'):
                control.transport_request('configure',operation,initialization,19444)
            invoke.assert_not_called()


class MaintenanceReviewBridgeTests(unittest.TestCase):
    def test_route_dispatches_only_fixed_read_and_rejects_foreign_selector(self):
        import installer
        with patch.object(installer.os, 'geteuid', return_value=0), patch.object(installer, 'verify_installer_payload'), \
                patch.object(installer, 'AgentControl') as bridge, redirect_stdout(io.StringIO()):
            bridge.return_value.maintenance_review.return_value = {}
            with patch.object(sys, 'argv', ['installer.py', 'agent-maintenance-review']):
                installer.main()
            bridge.return_value.maintenance_review.assert_called_once_with()
            bridge.reset_mock()
            with patch.object(sys, 'argv', ['installer.py', 'agent-maintenance-review', '--initialization', str(uuid.uuid4())]):
                with self.assertRaisesRegex(RuntimeError, 'Fixed local native agent action'):
                    installer.main()
            bridge.assert_not_called()

    def test_bridge_preserves_unavailable_inventory_and_rejects_private_identity_fields(self):
        control = AgentControl()
        value = {'schemaVersion': 1, 'initializationId': str(uuid.uuid4()),
                 'remoteEnabled': False, 'identity': None, 'executions': None,
                 'transactions': {'network': 'RECOVERY_REQUIRED'}}
        with patch.object(control, 'invoke', return_value=value) as invoke:
            self.assertEqual(control.maintenance_review(), value)
            invoke.assert_called_once_with('inspect-maintenance')
            value['identity'] = {'gatewayId': 'gateway-review', 'bindingGeneration': str(2**63 - 1),
                                 'certificateSha256': 'a' * 64}
            self.assertEqual(control.maintenance_review(), value)
            value['identity']['privateKey'] = 'unexpected'
            with self.assertRaisesRegex(RuntimeError, 'Unsupported gateway maintenance identity'):
                control.maintenance_review()


class NativeAgentBridgeTests(unittest.TestCase):
    def setUp(self):
        self.control=AgentControl();self.initial=str(uuid.uuid4());self.operation=str(uuid.uuid4());self.calls=[]
        self.current={'schemaVersion':1,'profile':'native-nonroot-v1','initializationId':self.initial,
                      'sourceManifestSha256':'a'*64,'nativeUid':997,'controlGid':996,'permission':'NONE',
                      'requestId':None,'readiness':'READY'}
        self.result={'schemaVersion':1,'requestId':self.operation,'state':'APPLIED','currentReadiness':'READY',
                     'canControl':True,'unitStarted':False,'remoteEnabled':False,'replayed':False}
        def invoke(action,*args):
            self.calls.append((action,args))
            return copy.deepcopy(self.current if action=='inspect' else self.result)
        self.mock=patch.object(self.control,'invoke',side_effect=invoke);self.mock.start();self.addCleanup(self.mock.stop)

    @staticmethod
    def observation(active=False,connections=0):
        blocks=[]
        for unit in UNITS:
            socket=unit.endswith('.socket')
            blocks.append('\n'.join(['Id='+unit,'ActiveState='+('active' if active else 'inactive'),'Job=',
                                      ('NConnections='+str(connections)) if socket else 'MainPID='+('42' if active else '0')]))
        return '\n\n'.join(blocks)+'\n'

    def services(self,raw=None):
        return patch.object(module.subprocess,'run',return_value=subprocess.CompletedProcess([],0,raw or self.observation()))

    def test_each_saved_action_verifies_current_root_before_opening_its_request(self):
        for action in ['authorize','complete','status']:
            self.calls.clear()
            with self.assertRaisesRegex(RuntimeError,'Different native installation'):
                self.control.request(action,self.operation,str(uuid.uuid4()))
            self.assertEqual(self.calls,[('inspect',())])

    def test_permission_changes_only_through_fixed_original_context_command(self):
        with self.services():value=self.control.request('authorize',self.operation,self.initial)
        self.assertEqual(value,self.result)
        self.assertEqual(self.calls[-1],('authorize-kura-remote-switch',('--request-id',self.operation,'--initialization-id',self.initial)))

    def test_running_or_connected_or_job_pending_services_refuse_before_authorization(self):
        for raw in [self.observation(active=True),self.observation(connections=1),self.observation().replace('Job=','Job=123')]:
            self.calls.clear()
            with self.services(raw),self.assertRaisesRegex(RuntimeError,'stopped original services'):
                self.control.request('authorize',self.operation,self.initial)
            self.assertEqual(self.calls,[('inspect',())])

    def test_real_socket_observation_has_connections_instead_of_a_service_pid(self):
        with self.services():value=self.control.overview()
        self.assertTrue(value['allStopped']);self.assertEqual(len(value['services']),5)
        sockets=[row for row in value['services'] if row['unit'].endswith('.socket')]
        self.assertEqual([(row['pid'],row['connections']) for row in sockets],[(None,0),(None,0)])

    def test_missing_or_duplicate_unit_or_malformed_kernel_fields_never_mean_stopped(self):
        raw=self.observation()
        for changed in [raw.split('\n\n',1)[1],raw+'\n'+raw,raw.replace('NConnections=0','MainPID=0'),raw.replace('MainPID=0','MainPID=-1')]:
            with self.services(changed),self.assertRaises(RuntimeError):self.control.overview()

    def test_completion_is_only_for_original_pending_request_and_never_regrants(self):
        for permission in ['NONE','GRANTED']:
            self.current.update(permission=permission,requestId=None if permission=='NONE' else self.operation)
            with self.assertRaisesRegex(RuntimeError,'original pending'):self.control.request('complete',self.operation,self.initial)
        self.current.update(permission='PENDING',requestId=str(uuid.uuid4()))
        with self.assertRaisesRegex(RuntimeError,'original pending'):self.control.request('complete',self.operation,self.initial)
        self.current['requestId']=self.operation
        with self.services():
            self.assertEqual(self.control.request('complete',self.operation,self.initial),self.result)

    def test_original_completion_rechecks_stop_after_overview(self):
        self.current.update(permission='PENDING',requestId=self.operation,readiness='REFUSED')
        with self.services():
            self.assertTrue(self.control.overview()['allStopped'])
        for raw in [self.observation(active=True),self.observation(connections=1),self.observation().replace('Job=','Job=123')]:
            with self.subTest(observation=raw):
                self.calls.clear()
                with self.services(raw),self.assertRaisesRegex(RuntimeError,'stopped original services'):
                    self.control.request('complete',self.operation,self.initial)
                self.assertEqual(self.calls,[('inspect',())])
                self.assertEqual(self.control.request('status',self.operation,self.initial),self.result)

    def test_damaged_public_inspection_never_becomes_a_ready_installation(self):
        for key,value in [('schemaVersion',True),('nativeUid',True),('controlGid',0),('sourceManifestSha256','bad'),
                          ('permission','OTHER'),('requestId',self.operation),('privateKey','forbidden')]:
            with self.subTest(key=key):
                original=copy.deepcopy(self.current);self.current[key]=value
                with self.assertRaises((RuntimeError,ValueError)):self.control.inspect()
                self.current=original

    def test_unknown_reply_is_observed_without_a_second_dispatch_and_extra_data_is_rejected(self):
        self.result={key:value for key,value in self.result.items() if key not in ['canControl','currentReadiness']}
        self.result['state']='UNKNOWN'
        self.assertEqual(self.control.request('status',self.operation,self.initial)['state'],'UNKNOWN')
        self.assertEqual(len([row for row in self.calls if row[0]!='inspect']),1)
        self.result['privateKey']='forbidden'
        with self.assertRaisesRegex(RuntimeError,'outcome is unverified'):self.control.request('status',self.operation,self.initial)

    def test_invalid_or_nil_ids_cannot_reach_a_root_request(self):
        for identity in ['',str(uuid.uuid4()).upper(),'00000000-0000-0000-0000-000000000000','../../other']:
            self.calls.clear()
            with self.assertRaises((RuntimeError,ValueError)):self.control.request('status',identity,self.initial)
            self.assertEqual(self.calls,[])

    def test_installer_routes_only_fixed_host_agent_arguments(self):
        import installer
        maintenance_id = str(uuid.uuid4())
        for action in ['authorize','complete','status']:
            arguments = ['installer','agent-'+action,'--operation',self.operation,'--initialization',self.initial]
            if action != 'status':
                arguments.extend(['--maintenance', maintenance_id])
            with self.subTest(action=action),patch.object(installer,'verify_installer_payload'),\
                    patch.object(installer,'AgentControl') as factory,patch.object(installer.os,'geteuid',return_value=0),\
                    patch.object(installer,'AgentMaintenance') as maintenance,patch.object(sys,'argv',arguments),redirect_stdout(io.StringIO()):
                factory.return_value.request.return_value={}
                maintenance.return_value.authorize.return_value={}
                installer.main()
                if action == 'status':
                    factory.return_value.request.assert_called_once_with(action,self.operation,self.initial)
                    maintenance.assert_not_called()
                else:
                    maintenance.return_value.authorize.assert_called_once_with(action,self.operation,self.initial,maintenance_id)
                    factory.return_value.request.assert_not_called()

    def test_installer_rejects_extra_paths_and_wrong_target_arguments_before_agent_construction(self):
        import installer
        for arguments in [['agent-overview','--operation',self.operation],
                          ['agent-status','--operation',self.operation],
                          ['agent-authorize','--operation',self.operation,'--initialization',self.initial],
                          ['agent-authorize','--operation',self.operation,'--initialization',self.initial,'--instance','other'],
                          ['agent-authorize','--operation',self.operation,'--initialization',self.initial,'--package','/tmp/other']]:
            with patch.object(installer,'verify_installer_payload'),patch.object(installer,'AgentControl') as factory,\
                    patch.object(installer.os,'geteuid',return_value=0),patch.object(sys,'argv',['installer',*arguments]):
                with self.assertRaisesRegex(RuntimeError,'Fixed local native agent'):installer.main()
                factory.assert_not_called()

    def test_installer_requires_host_admin_before_provenance_or_agent_dispatch(self):
        import installer
        with patch.object(installer,'verify_installer_payload') as verify,patch.object(installer,'AgentControl') as factory,\
                patch.object(installer.os,'geteuid',return_value=997),patch.object(sys,'argv',['installer','agent-overview']):
            with self.assertRaisesRegex(RuntimeError,'Host administrator'):installer.main()
            verify.assert_not_called();factory.assert_not_called()


@unittest.skipUnless(os.geteuid()==0,'disposable Root filesystem fixture required')
class NativeAgentPayloadTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.setup=Setup(Path(temporary.name));self.control=AgentControl(self.setup);self.payload={}
        for name in FILES:self.write(name,b'unit-only fixed native file: '+name.encode())
        self.write(module.PROGRAM,b'\x7fELF-test-image')
        self.write(SHARE+'package-v2',b'kura-management-agent-v2\n')
        files={name:hashlib.sha256(self.payload[name]).hexdigest() for name in FILES}
        self.write(SHARE+'native-profile.json',json.dumps({'schemaVersion':1,'profile':'native-nonroot-v1','files':files}).encode())
        self.write(SHARE+'source-manifest.json',json.dumps({'schemaVersion':2,'sourceFiles':[
            {'path':'packaging/'+FILES[name],'sha256':digest} for name,digest in files.items()
            if name!=module.PROGRAM]+[{'path':'src/bin/yofc-agent-admin.rs','sha256':'1'*64}]}).encode())
        self.hook='/var/lib/dpkg/info/kura-management-agent.postinst'
        record=json.dumps({'schemaVersion':1,'adminSha256':files[module.PROGRAM],'script':'postinst',
                 'profile':'native-nonroot-v1','pair':{
                 'sourceManifestSha256':hashlib.sha256(self.payload[SHARE+'source-manifest.json']).hexdigest(),
                 'unitSha256':files['/usr/lib/systemd/system/kura-management-agent-v2.service']}}).encode()
        self.write(self.hook,self.payload[module.PROGRAM]+record+len(record).to_bytes(4,'big')+b'YOFC-DEB-HOOK-v1\n')

    def write(self,name,data):
        path=self.setup.path(name);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        path.chmod(0o755 if name in (module.PROGRAM,getattr(self,'hook',None)) else 0o644)
        self.payload[name]=data;return path

    def test_root_paired_payload_is_checked_without_executing_fixture_programs(self):
        with patch.object(module.subprocess,'run') as run:
            self.control.verify();run.assert_not_called()

    def test_changed_dpkg_binding_refuses_before_execution(self):
        for changed in (self.payload[self.hook][:-1],self.payload[self.hook].replace(b'postinst',b'preinst!')):
            self.write(self.hook,changed)
            with self.assertRaises(RuntimeError): self.control.verify()

    def test_changed_admin_or_native_file_set_refuses_before_execution(self):
        self.write(module.PROGRAM,b'changed code')
        with patch.object(module.subprocess,'run') as run,self.assertRaisesRegex(RuntimeError,'Root source pair'):
            self.control.invoke('inspect')
        run.assert_not_called()

    def test_nonroot_owner_writable_parent_link_or_hardlink_is_never_imported(self):
        path=self.setup.path(module.PROGRAM)
        for damage,restore in [(lambda:os.chown(path,997,0),lambda:os.chown(path,0,0)),
                               (lambda:path.parent.chmod(0o777),lambda:path.parent.chmod(0o755)),
                               (lambda:os.link(path,path.with_name('other-link')),lambda:path.with_name('other-link').unlink())]:
            damage()
            try:
                with self.assertRaises(RuntimeError):self.control.verify()
            finally:restore()
        other=path.with_name('original');path.rename(other);path.symlink_to(other)
        with self.assertRaises(RuntimeError):self.control.verify()

    def test_duplicate_json_properties_are_rejected_without_last_value_wins(self):
        self.write(SHARE+'native-profile.json',b'{"schemaVersion":0,"schemaVersion":1}')
        with self.assertRaisesRegex(RuntimeError,'Duplicate native control'):self.control.verify()


if __name__=='__main__':unittest.main()

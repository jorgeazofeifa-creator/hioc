"""Focused PI5 durable storage, interpreter and completed-peer compatibility checks."""
import ast,hashlib,importlib.util,io,json,os
from pathlib import Path
from types import SimpleNamespace
import subprocess,sys,tempfile,unittest
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location('durable_test_'+name,ROOT/'tools'/(name+'.py'))
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
p=load('pe73_pi5_provision_environment');c=load('pe73_completion');g=load('pe73_completion_commands')
MOUNT='1 0 0:1 / / rw - overlay overlay rw\n2 1 8:1 /addon/data /data rw - ext4 /dev/sda1 rw\n'
class DurableProfileTests(unittest.TestCase):
    def test_engine_is_exact_accepted_immutable_code(self):
        engine=p.load_engine((ROOT/'tools/pe73_provision_environment.py').read_bytes().replace(b'\r\n',b'\n'))
        self.assertEqual(engine.VERSIONS,{'cryptography':'50.0.2','cffi':'2.0.0','pycparser':'2.23'})
        self.assertEqual(len(engine.WHEELS),6)
    def test_wrong_engine_fails_before_execution(self):
        with self.assertRaisesRegex(p.Blocked,'ENGINE_IDENTITY'):p.load_engine(b'unapproved')
    def root(self,version=(3,14,10),raw=b'python'):
        with patch.object(p.sys,'version_info',version),patch.object(p.Path,'read_bytes',return_value=raw):return p.environment_root()
    def test_actual_patch_uses_data_and_full_source_hash(self):
        root=self.root();self.assertEqual(root.parent,p.DATA);self.assertIn('py3.14.10-',root.name);self.assertTrue(root.name.endswith(hashlib.sha256(b'python').hexdigest()))
    def test_patch_change_selects_new_path_without_moving_old(self):self.assertNotEqual(self.root(),self.root((3,14,11)))
    def test_source_change_selects_new_path_without_resealing(self):self.assertNotEqual(self.root(),self.root(raw=b'new-python'))
    def parent(self,text=MOUNT,drift=False):
        engine=Mock();engine.ROOT=Path('/data/.hioc-pe73-provision-environment-fixture')
        a=SimpleNamespace(st_dev=1,st_ino=2);b=SimpleNamespace(st_dev=1,st_ino=3 if drift else 2)
        engine.owned_directory.side_effect=[SimpleNamespace(),a,b]
        with patch('builtins.open',return_value=io.StringIO(text)):p.persistent_parent(engine)
        return engine
    def test_observed_ext4_rw_data_and_0755_parent_accepted(self):self.parent()
    def test_overlay_data_refused(self):
        with self.assertRaisesRegex(p.Blocked,'PERSISTENT_DATA'):self.parent(MOUNT.replace('ext4','overlay'))
    def test_no_dedicated_data_mount_refused(self):
        with self.assertRaisesRegex(p.Blocked,'PERSISTENT_DATA'):self.parent(MOUNT.splitlines()[0]+'\n')
    def test_readonly_data_refused(self):
        with self.assertRaisesRegex(p.Blocked,'PERSISTENT_DATA'):self.parent(MOUNT.replace('/data rw','/data ro'))
    def test_duplicate_data_mount_refused(self):
        with self.assertRaisesRegex(p.Blocked,'PERSISTENT_DATA'):self.parent(MOUNT+MOUNT.splitlines()[1]+'\n')
    def test_nested_environment_mount_refused(self):
        with self.assertRaisesRegex(p.Blocked,'NESTED_ENVIRONMENT'):self.parent(MOUNT+'3 2 0:3 / /data/.hioc-pe73-provision-environment-fixture rw - tmpfs tmpfs rw\n')
    def test_data_identity_drift_refused(self):
        with self.assertRaisesRegex(p.Blocked,'IDENTITY_DRIFT'):self.parent(drift=True)
    def test_existing_owner_acl_checks_not_bypassed(self):
        engine=Mock();engine.owned_directory.side_effect=ValueError('unsafe')
        with self.assertRaises(ValueError),patch('builtins.open') as read:p.persistent_parent(engine)
        read.assert_not_called()
    def test_original_engine_install_and_seal_algorithms_unchanged(self):
        engine=p.load_engine((ROOT/'tools/pe73_provision_environment.py').read_bytes().replace(b'\r\n',b'\n'))
        before={name:ast.dump(node,include_attributes=False) for name in ('prepare','fingerprint','new_file','pip_command') for node in ast.parse((ROOT/'tools/pe73_provision_environment.py').read_bytes()).body if isinstance(node,ast.FunctionDef) and node.name==name}
        with patch.object(p,'environment_root',return_value=Path('/data/private_fixture')):result=p.profile(engine)
        self.assertIs(result,engine);self.assertEqual(str(result.ROOT).replace('\\','/').lstrip('/'),'data/private_fixture')
        self.assertEqual(len(before),4);self.assertIn('--require-hashes',result.pip_command(result.ROOT))
    def test_existing_or_partial_install_retained_without_retry(self):
        engine=p.load_engine((ROOT/'tools/pe73_provision_environment.py').read_bytes().replace(b'\r\n',b'\n'))
        with patch.object(engine,'target'),patch.object(engine.os.path,'lexists',return_value=True),patch.object(engine,'fetch') as fetch,self.assertRaisesRegex(engine.Blocked,'EXISTING_ENVIRONMENT_REFUSED'):engine.prepare()
        fetch.assert_not_called()
    def test_target_supported_cp31410_no_host_or_core_change(self):
        engine=p.load_engine((ROOT/'tools/pe73_provision_environment.py').read_bytes().replace(b'\r\n',b'\n'))
        with patch.object(engine.sys,'platform','linux'),patch.object(engine.sys,'version_info',(3,14,10)),patch.object(engine.platform,'python_implementation',return_value='CPython'),patch.object(engine.platform,'machine',return_value='aarch64'),patch.object(engine.sysconfig,'get_config_var',return_value=0),patch.object(engine.os,'getuid',return_value=0,create=True),patch.object(engine.os,'geteuid',return_value=0,create=True),patch.object(engine.os,'getgid',return_value=0,create=True),patch.object(engine.os,'getegid',return_value=0,create=True),patch.object(engine.Path,'is_file',return_value=True):engine.target()
    def test_profile_does_not_change_dependencies_or_toolkit(self):
        engine=p.load_engine((ROOT/'tools/pe73_provision_environment.py').read_bytes().replace(b'\r\n',b'\n'));old=json.dumps([engine.WHEELS,engine.TOOLKIT,engine.VERSIONS],sort_keys=True)
        with patch.object(p,'environment_root',return_value=Path('/data/private_fixture')):p.profile(engine)
        self.assertEqual(old,json.dumps([engine.WHEELS,engine.TOOLKIT,engine.VERSIONS],sort_keys=True))
    def test_preparation_one_attempt_and_no_credential_action(self):
        engine=Mock();engine.prepare.return_value=dict(RESULT='PASS_PI5_ISOLATED_PROVISIONING_ENVIRONMENT',native_smoke='PASS')
        with patch.object(p,'load_engine',return_value=engine),patch.object(p,'profile',return_value=engine),patch.object(p,'environment_root',return_value=engine.ROOT),patch.object(p.Path,'read_bytes',return_value=b'python'):receipt=p.prepare()
        engine.prepare.assert_called_once();self.assertFalse(receipt['prior_PI3_operations_repeated']);self.assertFalse(receipt['automatic_retry'])
    def test_interpreter_change_during_install_is_not_pass(self):
        engine=Mock();engine.ROOT=Path('/data/old_python_fixture');engine.prepare.return_value={'RESULT':'PASS_PI5_ISOLATED_PROVISIONING_ENVIRONMENT','native_smoke':'PASS'}
        with patch.object(p,'load_engine',return_value=engine),patch.object(p,'profile',return_value=engine),patch.object(p,'environment_root',return_value=Path('/data/new_python_fixture')),self.assertRaisesRegex(p.Blocked,'INTERPRETER_CHANGED_DURING_INSTALL'):p.prepare()
        engine.prepare.assert_called_once()
    def test_failure_sanitized_no_secret_or_recovery(self):
        with patch.object(p,'prepare',side_effect=RuntimeError('SECRET_SENTINEL')):receipt=p.main()
        self.assertNotIn('SECRET_SENTINEL',json.dumps(receipt));self.assertFalse(receipt['automatic_retry'])

class CompletedPeerTests(unittest.TestCase):
    def test_old_peer_constants_match_accepted_git_objects(self):
        raw=subprocess.check_output(['git','--no-replace-objects','show','0de881438007b39660fd3e730c0aa66961e1aae7:tools/pe73_completion.py'],cwd=ROOT)
        self.assertEqual(c.sha(raw),c.PI5_PEER_RUNNER_SHA)
        raw=subprocess.check_output(['git','--no-replace-objects','show','0de881438007b39660fd3e730c0aa66961e1aae7:tools/pe73-completion-package.json'],cwd=ROOT)
        self.assertEqual(c.sha(raw),c.PI5_PEER_MANIFEST)
    def test_actual_transfer_uses_only_old_pinned_peer_and_explicit_port(self):
        manifest=c.sha((ROOT/c.MANIFEST).read_bytes());result=Mock(returncode=0,stdout=b'{}')
        with patch.object(c.shutil,'which',return_value='ssh'),patch.object(c.subprocess,'run',return_value=result) as run:
            self.assertEqual(c.transfer('plan',manifest,12345),b'{}')
        args=run.call_args.args[0];self.assertIn('12345',args);self.assertIn(c.PI5_PEER_TOOLKIT+'/pe73_completion.py',args[-1]);self.assertIn(c.PI5_PEER_MANIFEST,args[-1]);self.assertIn(c.PI5_PEER_RUNNER_SHA,args[-1]);self.assertIn('StrictHostKeyChecking=yes',args);self.assertIn('BatchMode=yes',args)
    def test_wrong_local_manifest_cannot_invoke_ssh(self):
        with patch.object(c.subprocess,'run') as run,self.assertRaisesRegex(c.Stop,'LOCAL_TRANSFER_MANIFEST'):c.transfer('plan','0'*64,22)
        run.assert_not_called()
    def test_ha_request_does_not_prompt_or_repeat_prepare(self):
        q=Mock();binding=Mock();value={'helper_sha256':c.sha((ROOT/'tools/pe73_ha_provision.py').read_bytes()),'toolkit':c.PI5_PEER_TOOLKIT,'private_name':'hioc_pe73_'+'a'*16,'reference':'PE73_COMPLETION_'+'a'*32}
        q.create_request.return_value=(b'LOCAL_KEY_FIXTURE',b'PUBLIC_CSR_FIXTURE');fs=Mock();fs._root='/homeassistant';binding.d.native_filesystem.return_value=fs;files=Mock();files.parent='/homeassistant/'+value['private_name'];q.create_parent.return_value=(files,None)
        with patch.object(c.Path,'exists',return_value=False),patch.object(c,'transfer',side_effect=[c.canonical(value),c.canonical({'RESULT':'PASS_PUBLIC_CSR_IMPORTED'})]) as transfer,patch.object(c,'ha_namespace'),patch.object(c,'context'),patch.object(c,'prepare_backend') as prepare:
            receipt=c.ha_request(q,binding,'fixture',12345)
        self.assertEqual(receipt['RESULT'],'PASS_PI5_LOCAL_CLIENT_KEY_REQUEST');q.policy_input.assert_not_called();prepare.assert_not_called();self.assertEqual([call.args[2] for call in transfer.call_args_list],[12345,12345]);self.assertEqual(transfer.call_args_list[1].args[3],b'PUBLIC_CSR_FIXTURE')
    def test_local_cli_port_is_passed_without_reprompt(self):
        with patch.object(c.sys,'argv',['runner','ha-request','--manifest-sha','a'*64,'--ssh-port','12345']),patch.object(c,'run',return_value=None) as run:
            self.assertEqual(c.main(),0)
        run.assert_called_once_with('ha-request','a'*64,12345)
    def test_local_port_cannot_authorize_another_action(self):
        with patch.object(c.sys,'argv',['runner','deliver-ha','--manifest-sha','a'*64,'--ssh-port','12345']),patch.object(c,'run') as run,patch('builtins.print') as output:
            self.assertEqual(c.main(),1)
        run.assert_not_called();self.assertIn('SSH_PORT_PARAMETER_SCOPE',output.call_args.args[0])
    def test_missing_local_port_refused_without_prompt_or_transfer(self):
        q=Mock()
        with patch.object(c.Path,'exists',return_value=False),patch.object(c,'transfer') as transfer,self.assertRaisesRegex(c.Stop,'LOCAL_SSH_PORT_REQUIRED'):c.ha_request(q,Mock(),'fixture')
        transfer.assert_not_called();q.policy_input.assert_not_called()
    def test_command_requires_local_port_and_never_invents_default(self):
        with self.assertRaisesRegex(ValueError,'LOCAL_SSH_PORT_REQUIRED'):g.bootstrap('pi5','ha-request')
        command=g.bootstrap('pi5','ha-request',ssh_port=12345)
        self.assertIn('SSH_PORT=12345',command);self.assertIn('--ssh-port',command)
    def test_changed_peer_toolkit_stops_before_client_key(self):
        q=Mock();q.create_request.side_effect=AssertionError('must not generate');binding=Mock();value={'helper_sha256':c.sha((ROOT/'tools/pe73_ha_provision.py').read_bytes()),'toolkit':'/new/arbitrary/path'}
        with patch.object(c.Path,'exists',return_value=False),patch.object(c,'transfer',return_value=c.canonical(value)),self.assertRaisesRegex(c.Stop,'PEER_TOOLKIT_IDENTITY'):c.ha_request(q,binding,'fixture',12345)
        q.create_request.assert_not_called()
    def test_pi5_commands_use_data_new_package_and_no_old_env(self):
        for action in ('ha-request','ha-complete','deliver-ha','verify-ha'):
            command=g.bootstrap('pi5',action,ssh_port=12345);self.assertIn("HOME='/data'",command);self.assertNotIn('/root/.hioc-pe73-provision-environment',command);self.assertIn(c.sha((ROOT/c.MANIFEST).read_bytes()),command);self.assertLess(command.index('engine.target()'),command.index('os.mkdir(root,0o700)'))
            code=command.split('\n',1)[1].rsplit('\nPE73',1)[0];ast.parse(code)
    def test_pi3_ca_commands_preserve_completed_package(self):
        for role,action in [('pi3','import-client'),('ca','sign-client'),('pi3','complete-backend'),('pi3','guard-backend')]:
            command=g.installed(role,action);self.assertIn(c.PI5_PEER_MANIFEST,command);self.assertIn(c.PI5_PEER_RUNNER_SHA,command)
    def test_immutable_install_command_is_pi5_setup_only(self):
        command=g.environment_installation();code=command.split('\n',1)[1].rsplit('\nPE73_DURABLE',1)[0];ast.parse(code)
        self.assertNotIn('prepare-backend',command);self.assertNotIn('sudo ',command);self.assertIn(c.sha((ROOT/'tools/pe73_pi5_provision_environment.py').read_bytes()),command);self.assertIn('PE73_EXIT_STATUS',command)

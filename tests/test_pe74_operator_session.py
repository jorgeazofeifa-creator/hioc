import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
import uuid
from unittest.mock import patch
from test_pe74_bounded_prepare import load
from test_assets_schema import store as v1, ID
from hioc import assets
from hioc.asset_policy import PolicyStore, PolicyService
from hioc.availability_contract import digest

r=load('pe74_session_fixture','tools/pe74_operator_session.py')
OTHER='dev_1234567890abcdef'

class TestOperatorSession(unittest.TestCase):
    def test_no_observation_or_update_grant(self):
        ids=[ID,OTHER]
        original=dict(enabled=True,bind_address='192.168.100.252',ha_address='192.168.100.251',port=18443,
            server_certificate='/cert',server_key='/key',client_ca='/ca',
            issuer_trusts=[dict(enabled=True,actors={'operator':{op:ids for op in r.OPS|{'update'}}})],
            local_observation_trust={'enabled':True},observation_trusts=[],profile_file='/profiles')
        before=copy.deepcopy(original);out=r.narrowed(original)
        self.assertEqual(set(out['issuer_trusts'][0]['actors']['operator']),r.OPS)
        self.assertNotIn('observation_trusts',out);self.assertNotIn('local_observation_trust',out)
        self.assertEqual(original,before)
        original['issuer_trusts'][0]['actors']['operator']['get']=[ID]
        with self.assertRaises(r.Stop):r.narrowed(original)
    def test_actual_two_create_backups_and_request_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);s=PolicyStore(home,lock_path=home/'lock');s.ensure_directories()
            raw=assets.serialize_store(v1({}));s.store_path.write_bytes(raw);s.store_path.chmod(0o600)
            service=PolicyService(s,lambda _: 'strong')
            prior=service.migrate(r.sha(raw),writers_stopped=True)
            initial=set(s.backup_dir.glob('assets-*.json'));sha=r.sha(s.read_bytes(s.store_path))
            allowed={ID:True,OTHER:False}
            for key,val in allowed.items():
                cur=s.load_store()
                payload=dict(asset_id=key,store_epoch=cur['store_epoch'],expected_store_revision=cur['store_revision'],
                    expected_revision=None,operation_id=uuid.uuid4().hex,
                    fields=dict(expected_availability=val,infrastructure_device=False,infrastructure_type=None))
                self.assertEqual(service.mutate_policy('create',payload,'issuer','actor',lambda:True)['result'],'created')
            current=s.load_store();chosen=set(s.backup_dir.glob('assets-*.json'))-initial
            with patch.object(r,'INITIAL_STORE_SHA',sha):
                self.assertEqual(len(r.check_created(s,prior,current,chosen,allowed,digest('issuer'),digest('actor'))),2)
                with self.assertRaises(r.Stop):r.check_created(s,prior,current,chosen,{ID:False,OTHER:False},digest('issuer'),digest('actor'))
                with self.assertRaises(r.Stop):r.check_created(s,prior,current,chosen,allowed,digest('issuer'),digest('other'))
    def test_ha_config_operator_only_and_exact_restoration(self):
        packet={'ha':{'hioc_operator':{'operator':{'enabled':False,'operator_allowlist':['a']},
             'observations':{'enabled':False},'notifications':{'enabled':False}}}}
        settings=json.loads(r.ha_settings(packet))
        self.assertTrue(settings['operator']['enabled']);self.assertFalse(settings['observations']['enabled'])
        self.assertFalse(packet['ha']['hioc_operator']['operator']['enabled'])
        original=b'default_config:\n'
        with patch.object(r,'HA_BEFORE',r.sha(original)):
            active=r.activated_config(original,'hioc_pe73_0123456789abcdef')
            self.assertTrue(active.startswith(original));self.assertEqual(active.count(b'hioc_operator:'),1)
            with self.assertRaises(r.Stop):r.activated_config(original+b'x','hioc_pe73_0123456789abcdef')
    def test_acl_unknown_fails_closed(self):
        import errno
        with patch.object(os,'getxattr',side_effect=OSError(errno.EOPNOTSUPP,'unavailable')):
            with self.assertRaises(r.Stop):r.no_acl(3)
        with patch.object(os,'getxattr',side_effect=OSError(errno.ENODATA,'absent')):r.no_acl(3)
    def test_restore_refuses_changed_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            fd=os.open(tmp,os.O_RDONLY|os.O_DIRECTORY)
            try:
                native_read=r.read_at
                # Real descriptor/replace fixture, substitute only fixture owner.
                with patch.object(r,'no_acl'), patch.object(r,'read_at',side_effect=lambda parent,name,owner,mode,*a:native_read(parent,name,(os.getuid(),os.getgid()),mode,*a)):
                    r.new_at(fd,'configuration.yaml',b'original',0o644)
                    r.replace_config(fd,b'original',b'active','.stage')
                    with self.assertRaises(r.Stop):r.replace_config(fd,b'wrong',b'original','.restore')
                    r.replace_config(fd,b'active',b'original','.restore')
                    self.assertEqual(r.read_at(fd,'configuration.yaml',(0,0),0o644)[0],b'original')
            finally:os.close(fd)

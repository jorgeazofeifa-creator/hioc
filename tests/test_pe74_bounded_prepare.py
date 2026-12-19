import copy
import contextlib
import os
import tempfile
import importlib.util
from pathlib import Path
import stat
import sys
import types
import unittest
from unittest.mock import patch
import uuid

from hioc import availability_local_source as local
from hioc.availability_contract import digest
from hioc.availability_protocol import POPULATION_SCOPES
import test_pe7_network as fixture


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).resolve().parents[1]/path)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value


p=load('pe74_prepare_fixture','tools/pe74_bounded_prepare.py')
ev=load('pe74_capture_fixture','tools/pe6_protected_state_evidence.py')


class TestBoundedPreparation(unittest.TestCase):
    def profiles(self):
        profile,_,_=fixture.run()
        self.scope=patch.multiple(local,MAPPING=profile['source_definitions'][fixture.n.SOURCE]['mapping_sha256'],
            TARGET=digest(fixture.A.key),PEER=digest(fixture.B.key),COHORT=frozenset((digest(fixture.A.key),digest(fixture.B.key))))
        self.scope.start();self.addCleanup(self.scope.stop)
        return {fixture.A.key:profile,fixture.B.key:profile}

    def test_scope_exact_and_no_ha_observation_or_notifications(self):
        profiles=self.profiles()
        grants={op:dict(scope=scope,amendment='PE73_FULL_INVENTORY_ASSET_AUTHORIZATION_V1',acceptance_reference='original') for op,scope in POPULATION_SCOPES.items()}
        backend=dict(enabled=False,observation_trusts=[],issuer_trusts=[dict(enabled=False,issuer=uuid.uuid4().hex,
            key_id='operator',client_spki_sha256='b'*64,actors={'owner':grants,'other':{'get':['dev_'+'a'*16]}})],
            local_observation_trust=dict(enabled=False,sources={k:[fixture.n.SOURCE] for k in profiles}))
        original=copy.deepcopy(backend)
        a,b,c=p.scoped_configs(backend,{'enabled':False},profiles)
        self.assertEqual(backend,original)
        self.assertEqual(a['observation_trusts'],[])
        self.assertEqual(set(a['issuer_trusts'][0]['actors']),{'owner'})
        self.assertTrue(all(value==sorted(profiles) for value in a['issuer_trusts'][0]['actors']['owner'].values()))
        self.assertTrue(b['enabled']);self.assertFalse(c['notifications_enabled'])
        self.assertEqual(c['policy_profiles'],profiles)
        backend['issuer_trusts'][0]['actors']['owner']['create']=['dev_'+'a'*16]
        with self.assertRaises(p.Stop):p.scoped_configs(backend,{'enabled':False},profiles)

    def fp(self,kind=stat.S_IFREG|0o600,uid=1000,ino=10,mtime=1):
        return (1,ino,kind,uid,uid,1,30,mtime,mtime)

    def capture(self,rows):
        return types.SimpleNamespace(_objects={key:ev._Object(fp=v) for key,v in rows.items()})

    def test_exact_allowed_path_and_unrelated_state_denial(self):
        store=('producer_state',str(p.HOME/p.STORE))
        unrelated=('producer_state',str(p.HOME/'state/inventory/inventory.json'))
        lock=('locks',p.INCIDENT_LOCK)
        before=self.capture({store:self.fp(),unrelated:self.fp(),lock:self.fp(kind=stat.S_IFREG|0o644)})
        after=self.capture({store:self.fp(ino=11),unrelated:self.fp(mtime=2),lock:self.fp(mtime=2)})
        changes=p.compare(ev,before,after,p.HOME/'backups/assets/backup')
        self.assertEqual(len(changes),3)
        self.assertEqual(sum(c['allowed'] for c in changes),2)
        after=self.capture({store:self.fp(ino=11,uid=0),unrelated:self.fp(),lock:self.fp(ino=12)})
        self.assertEqual(sum(c['allowed'] for c in p.compare(ev,before,after,p.HOME/'backups/assets/backup')),0)

    def test_capture_chunks_complete_and_bound(self):
        class Fake:
            values={}
            def write(self,files,name,raw):self.values[name]=raw
            def read(self,files,name):return self.values[name]
        t=Fake();raw=b'x'*1200000
        p.write_capture(t,None,'before',raw)
        self.assertEqual(p.read_capture(t,None,'before'),raw)
        t.values['before.part-01']=b'y'
        with self.assertRaises(p.Stop):p.read_capture(t,None,'before')

    def test_native_prepare_real_empty_store_and_engine_in_isolation(self):
        from hioc.asset_policy import PolicyStore
        from hioc.assets import serialize_store
        from test_assets_schema import store as v1
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'hioc';root.mkdir(mode=0o700);private=root/'private';private.mkdir(mode=0o700)
            (root/'state/incidents').mkdir(parents=True)
            (root/'config').mkdir()
            asset_lock=str(Path(tmp)/'asset.lock');incident_lock=str(Path(tmp)/'incident.lock')
            scope=patch.multiple(p,HOME=root,PRIVATE=private,EVIDENCE=private/'bounded-preparation',
                ASSET_LOCK=asset_lock,INCIDENT_LOCK=incident_lock,TRUST_HASHES={})
            class Files:
                def __init__(self,parent,owner=None):self.parent=Path(parent)
                @contextlib.contextmanager
                def directory(self):
                    fd=os.open(self.parent,os.O_RDONLY|os.O_DIRECTORY)
                    try:yield fd
                    finally:os.close(fd)
            class Trust:
                def read(self,files,name):return (files.parent/name).read_bytes()
                def write(self,files,name,raw):
                    with (files.parent/name).open('xb') as f:f.write(raw)
                    (files.parent/name).chmod(0o600)
            class Controller:
                fs=None
                def verify(self):return None
            binding=types.SimpleNamespace(PrivateFiles=Files)
            d=types.SimpleNamespace(common_mutex=lambda _:contextlib.nullcontext())
            h=load('test_capture_metadata','tools/pe6_hostname_acceptance.py')
            profiles={'fake':{}}
            def observe(h,controller):
                config={}
                for path in private.iterdir():
                    if path.name!='bounded-preparation':config.update(h.metadata(path))
                return dict(code={},configuration=config,producer_state=h.metadata(root/'state'),
                    historical_journals=h.metadata(root/'backups'),runtime_root=h.fp(root.lstat()),
                    locks={str(x):h.metadata(x) for x in (Path(asset_lock),Path(incident_lock))},
                    schedule={},user_crontab=[0,'a'*64,'b'*64])
            def capture(h,ev,controller):
                raw=observe(h,controller)
                return ev.capture_protected(lambda:raw),raw
            # Historical PE5 endpoint projection is not available in this
            # isolated scratch fixture; native capture retains the real check.
            with scope,patch.object(p,'capture',capture),patch.object(ev,'_pe5_endpoint_observation',return_value={}):
                store=PolicyStore(root,lock_path=Path(asset_lock))
                store.ensure_directories()
                prior=v1();raw=serialize_store(prior)
                store.store_path.write_bytes(raw);store.store_path.chmod(0o600)
                t=Trust();files=Files(private)
                t.write(files,'profiles.json',p.canonical(profiles))
                configs=({'enabled':True},{'enabled':True},{'enabled':True,'policy_profiles':profiles,'notifications_enabled':False})
                result=p.native_prepare(t,h,ev,(d,Controller(),binding,files,store,prior,raw,configs),p.AUTH)
                self.assertEqual(result['result'],'BOUNDED_PREPARATION_VERIFIED')
                self.assertEqual(result['unauthorized_count'],0)
                self.assertTrue(store.durability_pair_confirmed(store.load_store()))
                self.assertEqual(store.load_store()['asset_count'],0)
                self.assertTrue((root/p.ENGINE).is_file())
                self.assertFalse((root/'config/pe7_availability.json').exists())
                self.assertFalse((root/p.OBS/'observations.json').exists())

    def test_existing_engine_may_not_be_overwritten(self):
        key=('producer_state',str(p.HOME/p.ENGINE))
        before=self.capture({key:self.fp()})
        after=self.capture({key:self.fp(ino=11)})
        self.assertFalse(p.compare(ev,before,after,p.HOME/'backups/assets/backup')[0]['allowed'])


if __name__=='__main__':unittest.main()

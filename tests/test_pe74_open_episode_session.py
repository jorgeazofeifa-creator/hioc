"""Finite new-episode/retirement semantics and actual guarded stale-revision rejection."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
import uuid
from unittest.mock import patch
from hioc import assets
from hioc.asset_policy import PolicyStore,PolicyService
from hioc.availability import evaluate,evaluation_snapshot
from hioc.availability_contract import digest,PolicyError
from hioc.availability_incidents import empty_state,apply_evaluation
from test_pe7_evaluation import at,profile,policy,observation,ID
from test_assets_schema import store
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=load('open_episode','tools/pe74_open_episode_session.py')
ha=load('open_episode_ha','tools/pe74_open_episode_ha.py')

class OpenEpisodeTest(unittest.TestCase):
    def test_episode_preservation_and_retirement(self):
        state=empty_state();key=digest(['pe7_expected_availability',ID]);prof=profile()
        def step(t,enabled,rev,sample,kind,changed):
            nonlocal state
            case=state['cases'].get(key);prev=state['evaluations'].get(ID)
            p=policy(enabled,rev);rows=[observation(sample,kind)]
            res=evaluate(p,'strong',prof,rows,prev['machine'] if prev else None,at(t),
                         case_open=bool(case and case['lifecycle']!='resolved'),policy_changed_at=at(changed))
            state=apply_evaluation(state,p,res);state['evaluations'][ID]=evaluation_snapshot(p,res,prof,rows)
            return res
        step(0,True,1,0,'NEGATIVE',0);step(12,True,1,12,'NEGATIVE',0)
        step(15,True,1,15,'POSITIVE',0);step(25,True,1,25,'POSITIVE',0)
        step(26,False,2,25,'POSITIVE',26);step(27,True,3,25,'POSITIVE',27)
        old=set(state['outbox']);self.assertEqual(len(old),2)
        self.assertEqual(state['cases'][key]['lifecycle'],'resolved')
        step(40,True,3,40,'NEGATIVE',27);step(52,True,3,52,'NEGATIVE',27)
        inc=digest([key,2]);kinds=('OUTAGE_STARTED',)
        r.check_case(state,key,inc,2,'active',None,'OFFLINE',old,kinds)
        step(53,False,4,52,'NEGATIVE',53);r.check_case(state,key,inc,2,'active','OPERATOR_DISABLED','NOT_MONITORED',old,kinds)
        step(55,False,4,55,'POSITIVE',53)
        result=step(56,True,5,55,'POSITIVE',56)
        self.assertEqual(result['reason_code'],'SOURCE_OUT_OF_ORDER');r.check_case(state,key,inc,2,'active',None,'UNKNOWN',old,kinds)
        step(57,True,5,57,'POSITIVE',56);r.check_case(state,key,inc,2,'recovering',None,'RECOVERING',old,kinds)
        step(67,True,5,67,'POSITIVE',56);kinds+=('OUTAGE_RECOVERED',)
        r.check_case(state,key,inc,2,'resolved',None,'AVAILABLE',old,kinds)
        step(68,False,6,67,'POSITIVE',68);r.check_case(state,key,inc,2,'resolved','OPERATOR_DISABLED','NOT_MONITORED',old,kinds,retired=True)
        step(90,True,7,67,'POSITIVE',90);r.check_case(state,key,inc,2,'resolved',None,'STALE',old,kinds,retired=True)
        self.assertTrue(all(x['state']=='CANCELLED' for x in state['outbox'].values()))
    def test_guard_real_revision_conflict_no_second_commit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);st=PolicyStore(root,lock_path=root/'asset.lock');st.ensure_directories();st.inventory_context=lambda _:('available',set());st.timestamp=lambda:at(0)
            raw=assets.serialize_store(store({}));st.store_path.write_bytes(raw);st.store_path.chmod(0o600)
            svc=PolicyService(st,lambda _:'strong');svc.migrate(hashlib.sha256(raw).hexdigest(),writers_stopped=True)
            for rev in range(1,15):
                current=st.load_store()
                svc.mutate_policy('create' if rev==1 else 'update',dict(asset_id=ID,store_epoch=current['store_epoch'],expected_store_revision=rev,expected_revision=None if rev==1 else current['assets'][ID]['revision'],operation_id=uuid.uuid4().hex,fields=dict(expected_availability=bool(rev%2==0))),'issuer','actor',lambda:True)
            current=st.load_store();self.assertEqual(current['store_revision'],15)
            gate=dict(asset_id=ID,store_epoch=current['store_epoch'],expected_store_revision=15,expected_revision=current['assets'][ID]['revision'],fields=dict(expected_availability=False))
            gatefile=root/'open-episode-v1-step-15.json';gatefile.write_bytes(r.canonical(gate));gatefile.chmod(0o600)
            dummy=root/'adapter.py';dummy.write_bytes(b'pass\n')
            original=PolicyService.mutate_policy
            self.addCleanup(setattr,PolicyService,'mutate_policy',original)
            import sys
            with patch.object(sys,'argv',['guard',str(dummy),r.sha(dummy.read_bytes()),str(root),'config',str(root)]):
                exec(compile(r.GUARD,'guard','exec'),{'__name__':'guard_fixture'})
            a=gate|{'operation_id':uuid.uuid4().hex};b=gate|{'operation_id':uuid.uuid4().hex}
            svc.mutate_policy('update',a,'issuer','actor',lambda:True)
            committed=st.store_path.read_bytes()
            with self.assertRaises(PolicyError) as c:svc.mutate_policy('update',b,'issuer','actor',lambda:True)
            self.assertEqual(c.exception.code,'REVISION_CONFLICT');self.assertEqual(st.store_path.read_bytes(),committed)
            marker=json.loads((root/'open-episode-v1-conflict.json').read_bytes())
            self.assertEqual(marker,dict(code='REVISION_CONFLICT',operation_ref=digest(b['operation_id']),gate_ref=digest(gate)))
            with self.assertRaises(PolicyError):svc.mutate_policy('update',b|{'fields':{'expected_availability':True}},'issuer','actor',lambda:True)
    def test_ha_new_scope_and_exact_configuration(self):
        before=b'default_config:\n'
        with patch.object(ha,'HA_BEFORE',ha.sha(before)):
            active=ha.activated_config(before,'hioc_pe73_0123456789abcdef')
        self.assertIn(b'# HIOC finite open episode v1',active);self.assertTrue(active.startswith(before))
        self.assertNotEqual(ha.HA_TX,ha.HA_TRANSITION_V4_TX)
        self.assertEqual(ha.UI_SECONDS,14400)
        self.assertEqual(ha.OPEN_AUTH,r.AUTH)
if __name__=='__main__':unittest.main()

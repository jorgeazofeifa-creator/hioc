"""Finite sequence: real temp policy store and actual evaluator, no live changes."""
from datetime import timedelta
import importlib.util
from pathlib import Path
import tempfile
import os
import subprocess
import sys
import json
import unittest
import uuid

from hioc import assets
from hioc.asset_policy import PolicyStore, PolicyService
from hioc.availability import evaluate,evaluation_snapshot
from hioc.availability_incidents import apply_evaluation,empty_state,validate_state
from hioc.availability_contract import digest,time_text
from test_assets_schema import store, TS
import test_pe7_network as fixture

spec=importlib.util.spec_from_file_location('transition',Path(__file__).resolve().parents[1]/'tools/pe74_policy_transition_session_v2.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class Transition(unittest.TestCase):
    def test_idle_stop_admission_is_exact_and_fail_closed(self):
        from copy import deepcopy
        valid=dict(result='STOP_TRANSITIONS_REVIEW_REQUIRED',error='HA_SESSION_NOT_READY',
            completed_steps=0,source_rounds=0,steps=[],store_revision=3,store_sha256='s',
            engine_sha256='e',observation_sha256='o',test_outbox=[
                dict(event_id=k,grant_present=False,state='PENDING_AUTHORIZATION') for k in ('a','b')],
            listener_active=False,notifications_dispatched=False,recurring_activation=False,
            automatic_retry=False,test_outbox_retired=False,historical_p_gap_preserved=True,
            protection_disposition='INDEPENDENT_REVIEW_REQUIRED',
            differences=[dict(session_candidate=False,allowed=False) for _ in range(10)])
        r.verify_idle_stop(valid,'s','e','o',['a','b'])
        for k,v in [('completed_steps',1),('source_rounds',1),('store_revision',4),('listener_active',True),('engine_sha256','drift')]:
            bad=deepcopy(valid);bad[k]=v
            with self.assertRaises(r.Stop):r.verify_idle_stop(bad,'s','e','o',['a','b'])
        bad=deepcopy(valid);bad['differences'][0]['session_candidate']=True
        with self.assertRaises(r.Stop):r.verify_idle_stop(bad,'s','e','o',['a','b'])

    def test_gate_rejects_non_exact_update_before_original(self):
        source = """
from hioc.asset_policy import PolicyService
from hioc.availability_contract import PolicyError
from pathlib import Path
import json,sys
p=Path(sys.argv[2])/'gate-payload.json'
payload=json.loads(p.read_text())
# Original method is not reached for any mismatched scope.
svc=object.__new__(PolicyService)
for op,modified in [('create',payload),('update',payload|{'fields':{'expected_availability':True}}),
    ('update',payload|{'expected_store_revision':2}),('update',payload|{'asset_id':'dev_0000000000000000'})]:
    try:svc.mutate_policy(op,modified,'issuer','actor',lambda:True)
    except PolicyError as e:assert e.code=='FORBIDDEN', e.code
    else:raise AssertionError('UNEXPECTED_MUTATION')
try:svc.mutate_policy('update',payload,'issuer','actor',lambda:True)
except AttributeError: print('EXACT_GATE_REACHED_NATIVE_METHOD')
else:raise AssertionError('EXPECTED_UNINITIALIZED_STORE')
"""
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);evidence=root/'evidence';evidence.mkdir(mode=0o700)
            adapter=root/'adapter.py';adapter.write_text(source)
            gate=dict(asset_id=fixture.A.key,store_epoch=uuid.uuid4().hex,expected_store_revision=3,expected_revision=1,fields=r.fields(False))
            f=evidence/'policy-transitions-v2-step-3.json';f.write_bytes(r.canonical(gate));f.chmod(0o600)
            (root/'gate-payload.json').write_text(json.dumps(gate|{'operation_id':uuid.uuid4().hex}))
            env=os.environ.copy();env['PYTHONPATH']=str(Path(__file__).resolve().parents[1]/'pi4/lib')
            result=subprocess.run([sys.executable,'-c',r.ADAPTER_GUARD,str(adapter),r.sha(adapter.read_bytes()),str(root),str(root/'unused.json'),str(evidence)],env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('EXACT_GATE_REACHED_NATIVE_METHOD',result.stdout)

    def test_exact_sequence_with_real_policy_commits_and_evaluation(self):
        ids=[fixture.A.key,fixture.B.key]; roles=dict(zip(('target','peer'),ids))
        with tempfile.TemporaryDirectory() as d:
            home=Path(d);s=PolicyStore(home,lock_path=home/'asset.lock')
            s.timestamp=lambda:TS;s.ensure_directories()
            s.inventory_context=lambda _:('available',set())
            svc=PolicyService(s,lambda _:'strong')
            raw=assets.serialize_store(store({}));s.store_path.write_bytes(raw);s.store_path.chmod(0o600)
            current=svc.migrate(r.sha(raw),writers_stopped=True)
            for key,val in zip(ids,(True,False)):
                svc.mutate_policy('create',dict(asset_id=key,store_epoch=current['store_epoch'],expected_store_revision=current['store_revision'],expected_revision=None,operation_id=uuid.uuid4().hex,fields=r.fields(val)),'issuer','actor',lambda:True)
                current=s.load_store()
            state=empty_state()
            def assess(at,rows=None,profile=None,negative=False):
                nonlocal state
                if rows is None: profile,rows,_=fixture.run(at=at,a=('NO_REPLY','NO_REPLY') if negative else ('REPLY','REPLY'))
                now=time_text(fixture.START+timedelta(seconds=at+20))
                for key,row in zip(ids,rows):
                    policy=dict(current['assets'][key],asset_id=key,store_epoch=current['store_epoch'])
                    case=state['cases'].get(digest(['pe7_expected_availability',key]))
                    previous=state['evaluations'].get(key)
                    result=evaluate(policy,'strong',profile,[row],previous['machine'] if previous else None,now,case_open=bool(case and case['lifecycle']!='resolved'))
                    state=apply_evaluation(state,policy,result)
                    state['evaluations'][key]=evaluation_snapshot(policy,result,profile,[row])
                validate_state(state)
                return [state['evaluations'][k]['evaluation']['availability_state'] for k in ids]
            for i in range(6): assess(i*67,negative=1<=i<=3)
            case_key=digest(['pe7_expected_availability',ids[0]])
            self.assertEqual(state['cases'][case_key]['lifecycle'],'resolved')
            event_ids=set(state['outbox']);self.assertEqual(len(event_ids),2)
            profile,rows,_=fixture.run(at=500);self.assertEqual(assess(500,rows,profile),['AVAILABLE','NOT_MONITORED'])
            for n,(role,fields,label,_) in enumerate(r.TRANSITIONS,1):
                key=roles[role];gate=dict(asset_id=key,store_epoch=current['store_epoch'],expected_store_revision=current['store_revision'],expected_revision=current['assets'][key]['revision'],fields=fields)
                backups=set(s.backup_dir.glob('assets-*.json'));prior_sha=r.sha(s.read_bytes(s.store_path))
                svc.mutate_policy('update',gate|{'operation_id':uuid.uuid4().hex},'issuer','actor',lambda:True)
                after=s.load_store()
                result=r.verified_transition(s,current,after,gate,set(s.backup_dir.glob('assets-*.json'))-backups,digest('issuer'),digest('actor'),prior_sha)
                self.assertEqual(result['store_revision'],3+n);current=after
                if n==10: profile,rows,_=fixture.run(at=900)
                at=900 if n==10 else 510 if n==1 else 600+n
                self.assertEqual(assess(at,rows,profile),['STALE' if n==8 else 'AVAILABLE' if n==10 else 'NOT_MONITORED','NOT_MONITORED'])
                self.assertEqual(state['cases'][case_key]['lifecycle'],'resolved')
                self.assertEqual(set(state['outbox']),event_ids)
                self.assertTrue(all(x['state']=='CANCELLED' and x['grant'] is None for x in state['outbox'].values()))
            self.assertEqual(current['store_revision'],13)
            for key,want in zip(ids,(True,False)):
                self.assertEqual({f:current['assets'][key][f] for f in r.fields(want)},r.fields(want))
            self.assertEqual([current['assets'][k]['revision'] for k in ids],[5,7])
if __name__=='__main__':unittest.main()

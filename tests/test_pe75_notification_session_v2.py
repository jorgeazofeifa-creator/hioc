import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch, Mock
from hioc.assets import AssetLockTimeout
from hioc.availability_contract import digest
from hioc.availability_incidents import empty_state,validate_state,apply_evaluation
from hioc.availability import evaluate,evaluation_snapshot
import test_pe7_evaluation as f

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pe75_notify_v2',ROOT/'tools/pe75_notification_session_v2.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def previous():
    state=empty_state()
    for n in range(4):
        key=digest(['event',n])
        state['outbox'][key]=dict(event={'event_id':key},asset_id=f.ID,store_epoch=f.EPOCH,policy_revision=1,
            evidence_sha256='a'*64,evidence_valid_until=f.at(0),state='CANCELLED',grant=None,off_revision=None,off_at=None)
    return validate_state(state)
class RetrySafety(unittest.TestCase):
    def test_retries_only_unchanged_acquisition(self):
        exc=AssetLockTimeout('LOCK_TIMEOUT','fixture')
        op=Mock(side_effect=[exc,'ok'])
        with patch.object(m.time,'sleep'):
            self.assertEqual(m.retry_lock(op,lambda:True),'ok')
        self.assertEqual(op.call_count,2)
        op=Mock(side_effect=[exc,'never'])
        with self.assertRaises(m.Stop):m.retry_lock(op,lambda:False)
        self.assertEqual(op.call_count,1)
    def test_other_error_never_retried(self):
        op=Mock(side_effect=RuntimeError('uncertain'))
        with self.assertRaises(RuntimeError):m.retry_lock(op,lambda:True)
        self.assertEqual(op.call_count,1)
    def test_prior_before_reservation(self):
        a=previous()
        self.assertEqual(m.reconcile_engine(a,copy.deepcopy(a),[],'same','same',False,f.EPOCH,[],{},'target','peer'),'LOCK_BEFORE_FIRST_RESERVATION')
        b=copy.deepcopy(a);b['process_epoch']='11111111111141118111111111111111'
        with self.assertRaises(m.Stop):m.reconcile_engine(a,b,[],'same','same',False,f.EPOCH,[],{},'target','peer')
        self.assertEqual(m.reconcile_engine(a,b,[],'same','same',True,f.EPOCH,[],{},'target','peer'),'RESERVATION_WITHOUT_NEW_OBSERVATION')
    def test_old_event_change_refused(self):
        a=previous();b=copy.deepcopy(a);b['outbox'][next(iter(b['outbox']))]['state']='PENDING_AUTHORIZATION'
        with self.assertRaises(m.Stop):m.reconcile_engine(a,b,[],'same','same',False,f.EPOCH,[],{},'target','peer')
    def test_committed_positive_baseline_exact_replay(self):
        a=previous();b=copy.deepcopy(a);b['process_epoch']='11111111111141118111111111111111'
        target=f.ID;peer='dev_1111111111111111'
        profiles={target:f.profile(),peer:f.profile()}
        pol1={**f.policy(),'attachment':'strong'};pol2={**f.policy(False),'asset_id':peer,'attachment':'strong'}
        policies=[(pol1,f.at(0)),(pol2,f.at(0))]
        rows=[f.observation(10,'POSITIVE'),dict(f.observation(10,'POSITIVE'),asset_id=peer,device_id=peer)]
        for policy,changed in policies:
            aid=policy['asset_id'];selected=[x for x in rows if x['asset_id']==aid]
            result=evaluate(policy,'strong',profiles[aid],selected,None,f.at(10),case_open=False,policy_changed_at=changed)
            b=apply_evaluation(b,policy,result)
            b['evaluations'][aid]=evaluation_snapshot(policy,result,profiles[aid],selected)
        # Isolate the already separately tested production batch ingress constraints.
        with patch('hioc.availability_recurrence.batch_digest'):
            self.assertEqual(m.reconcile_engine(a,b,rows,'before','after',True,f.EPOCH,policies,profiles,digest(target),digest(peer)),'FIRST_BASELINE_EVALUATION_REPRODUCED')
            b['legacy_active']={'unexpected':True}
            with self.assertRaises(m.Stop):m.reconcile_engine(a,b,rows,'before','after',True,f.EPOCH,policies,profiles,digest(target),digest(peer))

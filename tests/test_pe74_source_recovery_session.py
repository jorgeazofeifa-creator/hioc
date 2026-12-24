"""Recovery-only continuation fixtures using retained active case semantics."""
import copy
from datetime import timedelta
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
import uuid
from unittest.mock import patch

from hioc.availability import evaluate,evaluation_snapshot
from hioc.availability_incidents import apply_evaluation,empty_state
from hioc.availability_contract import digest,time_text
import test_pe7_network as fixture
import test_pe74_source_evaluation_session_v3 as prior_fixture

spec=importlib.util.spec_from_file_location('recover',Path(__file__).resolve().parents[1]/'tools/pe74_source_recovery_session.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class Recovery(unittest.TestCase):
    def test_recovery_after_stopped_source_epoch_and_stale_gap(self):
        ids=[fixture.A.key,fixture.B.key]
        policies=[dict(asset_id=k,store_epoch=fixture.EPOCH,revision=1,expected_availability=e,
            infrastructure_device=False,infrastructure_type=None) for k,e in zip(ids,(True,False))]
        state=empty_state();incident=None
        def step(at,negative=False):
            nonlocal state
            profile,rows,_=fixture.run(at=at,a=('NO_REPLY','NO_REPLY') if negative else ('REPLY','REPLY'))
            now=time_text(fixture.START+timedelta(seconds=at+20))
            for policy,row in zip(policies,rows):
                k=policy['asset_id'];case=state['cases'].get(digest(['pe7_expected_availability',k]))
                previous=state['evaluations'].get(k)
                evaluation=evaluate(policy,'strong',profile,[row],previous['machine'] if previous else None,now,case_open=bool(case and case['lifecycle']!='resolved'))
                state=apply_evaluation(state,policy,evaluation)
                state['evaluations'][k]=evaluation_snapshot(policy,evaluation,profile,[row])
            return rows
        for index in range(4):step(index*67,negative=index>0)
        key=digest(['pe7_expected_availability',ids[0]])
        incident=state['cases'][key]['incident_id'];event=next(iter(state['outbox']))
        original=copy.deepcopy(state['outbox'][event])
        with patch.multiple(r,INCIDENT=incident,OUTAGE_EVENT=event):
            r.check_active(state,ids)
        old_epoch=fixture.EPOCH
        new_epoch=uuid.uuid4().hex
        with patch.object(fixture,'EPOCH',new_epoch):
            step(3600)
            self.assertEqual(state['cases'][key]['lifecycle'],'recovering')
            self.assertEqual(state['evaluations'][ids[0]]['machine']['positive_count'],1)
            self.assertIn(old_epoch,next(iter(state['evaluations'][ids[0]]['machine']['sources'].values()))['retired_epochs'])
            self.assertEqual(state['outbox'][event],original)
            step(3667)
            self.assertEqual(state['cases'][key]['lifecycle'],'resolved')
            self.assertEqual(state['cases'][key]['incident_id'],incident)
            self.assertEqual(state['evaluations'][ids[0]]['machine']['positive_count'],2)
            self.assertEqual(state['outbox'][event],original)
            self.assertEqual({x['event']['event_kind'] for x in state['outbox'].values()},{'OUTAGE_STARTED','OUTAGE_RECOVERED'})
            self.assertTrue(all(x['grant'] is None and x['state']=='PENDING_AUTHORIZATION' for x in state['outbox'].values()))
    def test_recovery_gate_rejects_peer_negative_without_transport(self):
        source='''
from pathlib import Path
import json
def timed_out(*args):pass
def private_file(x):return x
def strict_json(raw,**kwargs):return json.loads(raw)
def assessment():return None
def send_round(*args,**kwargs):raise AssertionError("must not transport")
def run(config):
    send_round(None,None,None,None,None,None,None,config["rows"],None)
'''
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'config.json'
            path.write_text(json.dumps({'rows':[{'evidence_kind':'POSITIVE'},{'evidence_kind':'NEGATIVE'}]}))
            code='raw='+repr(source.encode())+';path="fixture.py";config='+repr(str(path))+'\nimport json,signal,http.client'+r.SOURCE_WRAPPER.split('import json,signal,http.client',1)[1]
            out=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True)
            self.assertEqual(out.returncode,2,out.stdout+out.stderr)
            self.assertEqual(json.loads(out.stdout),dict(result='RECOVERY_EVIDENCE_NOT_READY',evidence=['POSITIVE','NEGATIVE']))
    def test_authenticated_real_positive_through_recovery_wrapper(self):
        # Reuse real signed loopback/durable store proof with the recovery gate.
        case=prior_fixture.SourceEval('test_real_signed_mtls_submission_with_diagnostic_wrapper')
        with patch.object(prior_fixture,'r',r):case.test_real_signed_mtls_submission_with_diagnostic_wrapper()

if __name__=='__main__':unittest.main()

"""Focused finite application-path fixture (no actual traffic or host writes)."""
import copy
from datetime import timedelta
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS

from hioc import availability_local_source as local
from hioc.availability import evaluate, evaluation_snapshot
from hioc.availability_incidents import apply_evaluation, empty_state
from hioc.availability_contract import digest, time_text
import test_pe7_network as fixture
spec=importlib.util.spec_from_file_location('source_eval',Path(__file__).resolve().parents[1]/'tools/pe74_source_evaluation_session_v2.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class SourceEval(unittest.TestCase):
    def test_bounded_failure_diagnostic(self):
        import json,subprocess,sys,tempfile
        compile(r.SOURCE_WRAPPER,'wrapper','exec')
        base=dict(result='SOURCE_FAILURE',stage='SUBMISSION_RECEIPT',code='SUBMISSION_NOT_CONFIRMED',
                  http_status=403,backend_error='TRUST_INVALID')
        self.assertEqual(r.source_failure(base),base)
        for changed in ({'stage':'private path'},{'backend_error':'secret'},{'http_status':True},{'extra':'secret'}):
            with self.assertRaises(r.Stop):r.source_failure(base|changed)
        # Run the diagnostic portion with a synthetic verified source and fake
        # HTTP transport; no socket, root privilege, or production files.
        source = '''
from pathlib import Path
from hioc.availability_contract import PolicyError
import http.client
def timed_out(*args):pass
def private_file(x):return x
def strict_json(*args,**kwargs):return {}
def assessment():return None
class MockResponse:
    status=403
    def read(self,n):return b'{"error_code":"TRUST_INVALID","sensitive":"DO_NOT_PRINT"}'
class MockConnection:
    def getresponse(self):return MockResponse()
http.client.HTTPSConnection=MockConnection
def send_round():
    http.client.HTTPSConnection().getresponse().read(8193)
    raise PolicyError("SUBMISSION_NOT_CONFIRMED")
def run(config):
    assessment()
    send_round()
'''
        with tempfile.TemporaryDirectory() as d:
            config=Path(d)/'config.json';config.write_text('{}')
            code='raw='+repr(source.encode())+';path="fixture.py";config='+repr(str(config))+'\nimport json,signal,http.client'+r.SOURCE_WRAPPER.split('import json,signal,http.client',1)[1]
            out=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True)
            self.assertEqual(out.returncode,1,out.stderr)
            self.assertEqual(json.loads(out.stdout),base)
            self.assertNotIn('DO_NOT_PRINT',out.stdout)
    def test_narrow_grants(self):
        v=dict(enabled=True,local_observation_trust={'enabled':True},issuer_trusts=[{'enabled':True}],observation_trusts=[])
        out=r.narrow_source(v)
        self.assertFalse(out['issuer_trusts'][0]['enabled'])
        self.assertTrue(out['local_observation_trust']['enabled'])
        self.assertTrue(v['issuer_trusts'][0]['enabled'])
        with self.assertRaises(r.Stop):r.narrow_source(v|{'observation_trusts':[{}]})
    def test_round_receipt_verified_against_persisted_rows(self):
        profile,rows,_=fixture.run()
        ids=[fixture.A.key,fixture.B.key]
        now=time_text(fixture.START+timedelta(seconds=20))
        value=dict(result='OBSERVATIONS_RECEIVED',round=1,completed_requests=6,receipt_sha256=digest(rows),
                   sample_ids=[x['sample_id'] for x in rows],evidence=['POSITIVE','POSITIVE'],observed_at=rows[0]['observed_at'])
        with patch.object(local,'COHORT',frozenset(map(digest,ids))),patch.object(local,'TARGET',digest(ids[0])),patch.object(local,'PEER',digest(ids[1])),patch.object(r,'now',return_value=now):
            self.assertEqual(r.round_receipt(value,1,list(reversed(rows)),ids,'POSITIVE'),rows)
            with self.assertRaises(r.Stop):r.round_receipt(value|{'receipt_sha256':'0'*64},1,rows,ids,'POSITIVE')
            with self.assertRaises(r.Stop):r.round_receipt(value,1,rows,ids,'NEGATIVE')
    def test_expected_six_state_lifecycle_and_pending_outbox(self):
        ids=[fixture.A.key,fixture.B.key];state=empty_state();incident=None
        policies=[dict(asset_id=k,store_epoch=fixture.EPOCH,revision=1,expected_availability=e,
            infrastructure_device=False,infrastructure_type=None) for k,e in zip(ids,(True,False))]
        for n,(_,kind,expected,lifecycle,outbox) in enumerate(r.PLAN):
            profile,rows,_=fixture.run(at=n*r.CADENCE,a=('NO_REPLY','NO_REPLY') if kind=='NEGATIVE' else ('REPLY','REPLY'))
            now=time_text(fixture.START+timedelta(seconds=n*r.CADENCE+20))
            for policy,row in zip(policies,rows):
                key=policy['asset_id'];case=state['cases'].get(digest(['pe7_expected_availability',key]))
                prior=state['evaluations'].get(key)
                result=evaluate(policy,'strong',profile,[row],prior['machine'] if prior else None,now,case_open=bool(case and case['lifecycle']!='resolved'))
                state=apply_evaluation(state,policy,result)
                state['evaluations'][key]=evaluation_snapshot(policy,result,profile,[row])
            def read(key):
                snap=state['evaluations'][key];e=copy.deepcopy(snap['evaluation'])
                e['freshness']='FRESH' if key==ids[0] else 'UNKNOWN'
                return dict(result='READ',policy_binding='CURRENT',current_policy_revision=1,applied_policy_revision=1,
                    expected_availability=key==ids[0],evaluation=e,observations=snap['observations'])
            incident,detail=r.check_state(state,NS(read=read),ids,expected,lifecycle,outbox,incident)
            self.assertEqual(detail['states'],[expected,'NOT_MONITORED'])
        self.assertEqual(len(state['outbox']),2)
        self.assertTrue(all(x['grant'] is None for x in state['outbox'].values()))
if __name__=='__main__':unittest.main()

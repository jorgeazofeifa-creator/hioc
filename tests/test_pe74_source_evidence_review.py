"""Read-only review fixtures: real evaluator/incident semantics, no native writes."""
import copy
from datetime import timedelta
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

from hioc.availability import evaluate,evaluation_snapshot
from hioc.availability_incidents import empty_state,apply_evaluation
from hioc.availability_contract import digest,time_text
from hioc import availability_local_source as local
import test_pe7_network as fixture
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('review',Path(__file__).resolve().parents[1]/'tools/pe74_source_evidence_review.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class SourceEvidenceReview(unittest.TestCase):
    def test_resolved_event_review_and_drift_refusal(self):
        ids=[fixture.A.key,fixture.B.key];state=empty_state()
        policies=[dict(asset_id=k,store_epoch=fixture.EPOCH,revision=1,expected_availability=e,
            infrastructure_device=False,infrastructure_type=None) for k,e in zip(ids,(True,False))]
        for n in range(6):
            profile,rows,_=fixture.run(at=n*67,a=('NO_REPLY','NO_REPLY') if 1<=n<=3 else ('REPLY','REPLY'))
            now=time_text(fixture.START+timedelta(seconds=n*67+20))
            for policy,row in zip(policies,rows):
                key=policy['asset_id'];case=state['cases'].get(digest(['pe7_expected_availability',key]))
                prior=state['evaluations'].get(key)
                value=evaluate(policy,'strong',profile,[row],prior['machine'] if prior else None,now,case_open=bool(case and case['lifecycle']!='resolved'))
                state=apply_evaluation(state,policy,value)
                state['evaluations'][key]=evaluation_snapshot(policy,value,profile,[row])
        incident=next(iter(state['cases'].values()))['incident_id']
        expected=[dict(event_id=k,event_kind=e['event']['event_kind'],state='PENDING_AUTHORIZATION') for k,e in state['outbox'].items()]
        last=dict(evaluated_at=now,observed_at=rows[0]['observed_at'],source_receipt_sha256=digest(rows),sample_ids=[x['sample_id'] for x in rows])
        q=NS(INCIDENT=incident,now=lambda:time_text(fixture.START+timedelta(seconds=10000)))
        with patch.multiple(local,COHORT=frozenset(map(digest,ids)),TARGET=digest(ids[0]),PEER=digest(ids[1])):
            report=r.inspect_final(q,state,rows,ids,last,expected)
            self.assertTrue(all(x['evidence_expired'] and not x['grant_present'] for x in report))
            corrupt=copy.deepcopy(state);next(iter(corrupt['outbox'].values()))['state']='AUTHORIZED'
            with self.assertRaises(r.Stop):r.inspect_final(q,corrupt,rows,ids,last,expected)
            with self.assertRaises(r.Stop):r.inspect_final(q,state,rows,ids,last|{'source_receipt_sha256':'0'*64},expected)

if __name__=='__main__':unittest.main()

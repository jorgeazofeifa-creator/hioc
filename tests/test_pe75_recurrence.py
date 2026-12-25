"""PE-7.5 deterministic scheduling and source scope, no live network."""
import copy
import unittest
from unittest.mock import patch,Mock
import uuid
from hioc import availability_recurrence as r, availability_local_source as local
from hioc.availability_contract import digest,PolicyError
import test_pe7_network as fixture


def uid():return uuid.uuid4().hex


class Cadence(unittest.TestCase):
    def setUp(self):self.boot=uid(); self.epoch=uid()
    def plan(self,p=None,slot=100,ns=100,boot=None,new=None):
        return r.plan_round(p,boot=boot or self.boot,slot=slot,monotonic_ns=ns*r.NS,new_epoch=new or (lambda:self.epoch))
    def baseline(self):return r.complete_round(self.plan()[1],'ACK')
    def test_healthy_cycles_and_duplicate(self):
        prior=self.baseline()
        for i in range(1,4):
            code,res=self.plan(prior,slot=100+i,ns=100+60*i,new=Mock(side_effect=AssertionError))
            self.assertEqual(code,'RESERVE');self.assertEqual(res['epoch'],self.epoch)
            prior=r.complete_round(res,'ACK')
            self.assertEqual(self.plan(prior,slot=100+i,ns=101+60*i),('SKIP_SLOT',None))
    def test_missed_slots_not_replayed(self):
        code,new=self.plan(self.baseline(),slot=105,ns=400)
        self.assertEqual((code,new['slot'],new['epoch']),('RESERVE',105,self.epoch))
    def test_early_or_reversed(self):
        p=self.baseline()
        self.assertEqual(self.plan(p,slot=101,ns=144),('SKIP_TOO_EARLY',None))
        self.assertEqual(self.plan(p,slot=99,ns=160),('STOP_CLOCK_REVERSED',None))
        self.assertEqual(self.plan(p,slot=101,ns=99),('STOP_CLOCK_REVERSED',None))
    def test_restart_and_uncertainty(self):
        p=self.baseline(); new=uid()
        code,v=self.plan(p,slot=101,ns=1,boot=uid(),new=lambda:new)
        self.assertEqual((code,v['epoch']),('RESERVE',new))
        self.assertEqual(self.plan(v,slot=102,ns=200),('STOP_UNCERTAIN',None))
        with self.assertRaises(PolicyError):r.complete_round(v,'DELIVERY_UNKNOWN')
    def test_known_pre_submission_failure(self):
        p=r.complete_round(self.plan()[1],'NO_SUBMISSION')
        self.assertEqual(self.plan(p,slot=101,ns=160)[0],'RESERVE')
        self.assertEqual(self.plan(p)[0],'SKIP_SLOT')


class Scope(unittest.TestCase):
    def setUp(self):
        self.profile,self.rows,_=fixture.run()
        self.scope=patch.multiple(local,MAPPING=self.profile['source_definitions'][fixture.n.SOURCE]['mapping_sha256'],
            TARGET=digest(fixture.A.key),PEER=digest(fixture.B.key),COHORT=frozenset((digest(fixture.A.key),digest(fixture.B.key))))
        self.scope.start();self.addCleanup(self.scope.stop)
    def test_peer_negative_is_narrowed_without_faking_sample(self):
        profile,rows,_=fixture.run(b=('NO_REPLY','NO_REPLY')); original=copy.deepcopy(rows)
        narrowed=r.qualified_batch(profile,rows)
        self.assertEqual(rows,original);self.assertEqual(narrowed[0],rows[0])
        self.assertEqual(narrowed[1]['evidence_kind'],'UNKNOWN')
        self.assertEqual(narrowed[1]['sample_id'],rows[1]['sample_id'])
        self.assertEqual(narrowed[1]['source_sha256'],rows[1]['source_sha256'])
        fixture.n.validate_ingress(narrowed[1],profile['source_definitions'][fixture.n.SOURCE],fixture.START+fixture.timedelta(seconds=24))
    def test_qualified_target_negative_and_positive_unchanged(self):
        p,rows,_=fixture.run(a=('NO_REPLY','NO_REPLY'))
        self.assertEqual(r.qualified_batch(p,rows),rows)
        self.assertEqual(r.qualified_batch(self.profile,self.rows),self.rows)
    def test_bad_control_or_scope_still_rejected(self):
        p,rows,_=fixture.run(a=('NO_REPLY','NO_REPLY'))
        rows[1]['evidence_kind']='UNKNOWN'
        with self.assertRaises(PolicyError):r.qualified_batch(p,rows)
        with self.assertRaises(PolicyError):r.qualified_batch(p,rows[:1])
    def test_one_collection_boundary(self):
        initial=Mock();initial.profile.return_value=self.profile;initial.targets=[fixture.A,fixture.B]
        collector=Mock(return_value=(self.profile,self.rows,{'completed_requests':6}))
        snap=Mock();epoch=self.rows[0]['source_epoch']
        self.assertEqual(r.collect_one(initial,snap,epoch,collector=collector)[1],self.rows)
        collector.assert_called_once_with(initial,snap,epoch)
        collector.return_value=(self.profile,self.rows,{'completed_requests':7})
        with self.assertRaises(PolicyError):r.collect_one(initial,snap,epoch,collector=collector)

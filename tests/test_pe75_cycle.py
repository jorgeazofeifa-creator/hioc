"""PE-7.5 complete cycle admission and current-receipt boundary fixtures."""
import copy, importlib.util, json, os, tempfile, unittest, uuid
from pathlib import Path
from unittest.mock import Mock,patch
from hioc import availability_recurrence as r,availability_local_source as local
from hioc.availability_contract import digest,PolicyError,canonical
import test_pe7_network as fixture
spec=importlib.util.spec_from_file_location('cycle',Path(__file__).resolve().parents[1]/'pi4/bin/hioc-pe75-recurring-cycle.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

def uid():return uuid.uuid4().hex

def empty():return dict(schema_version=1,last_cycle_slot=None,source=None)

class MemoryJournal:
    def __init__(self):self.value=empty();self.writes=[]
    def read(self):return copy.deepcopy(self.value)
    def write(self,old,new):
        assert old==self.value
        self.writes.append(copy.deepcopy(new));self.value=copy.deepcopy(new)

class Cycle(unittest.TestCase):
    def setUp(self):
        self.j=MemoryJournal();self.boot=uid();self.epoch=uid();self.engine=Mock(return_value=0);self.admit=Mock()
        self.source=Mock(side_effect=lambda e:dict(result='ACK',epoch=e,batch_sha256='a'*64,completed_requests=6))
    def cycle(self,slot=100,**kw):
        opts=dict(boot=self.boot,slot=slot,tick=(slot*60)*r.NS,epoch_factory=lambda:self.epoch,admit=self.admit,source=self.source,engine=self.engine);opts.update(kw)
        return c.execute_cycle(self.j,**opts)
    def test_three_cycles_one_epoch_durable_before_probe(self):
        def source(e):
            self.assertEqual(self.j.value['source']['outcome'],'RESERVED');return dict(result='ACK',epoch=e,batch_sha256='a'*64,completed_requests=6)
        for i in range(100,103):
            self.assertEqual(self.cycle(i,source=source)['source'],'ACK');self.assertEqual(self.j.value['source']['epoch'],self.epoch)
        self.assertEqual(self.engine.call_count,3);self.engine.assert_called_with('a'*64)
    def test_duplicate_no_engine_or_probe(self):
        self.cycle();self.assertEqual(self.cycle()['result'],'SKIP_DUPLICATE_CYCLE');self.assertEqual(self.engine.call_count,1);self.assertEqual(self.source.call_count,1)
    def test_uncertainty_freezes_source_but_not_engine(self):
        self.source.return_value={'result':'UNCERTAIN'};self.source.side_effect=None
        self.assertEqual(self.cycle()['source'],'SOURCE_UNCERTAIN');self.assertEqual(self.j.value['source']['outcome'],'RESERVED')
        self.assertEqual(self.cycle(101)['source'],'STOP_UNCERTAIN');self.assertEqual(self.source.call_count,1);self.assertEqual(self.engine.call_count,2);self.engine.assert_called_with('UNAVAILABLE')
    def test_no_submission_later_fresh_slot(self):
        self.source.side_effect=None;self.source.return_value={'result':'NO_SUBMISSION'}
        self.assertEqual(self.cycle()['source'],'NO_SUBMISSION');self.assertEqual(self.j.value['source']['outcome'],'NO_SUBMISSION');self.cycle(101);self.assertEqual(self.source.call_count,2)
    def test_epoch_denied_legacy_continues(self):
        self.admit.side_effect=PolicyError('BUSY');self.assertEqual(self.cycle()['source'],'EPOCH_NOT_ADMITTED');self.source.assert_not_called();self.engine.assert_called_once_with('UNAVAILABLE')
    def test_reservation_write_failure_no_source(self):
        self.j.write=Mock(side_effect=OSError());self.cycle();self.source.assert_not_called();self.engine.assert_called_once_with('UNAVAILABLE')
    def test_ack_persist_failure_never_passes_receipt(self):
        real=self.j.write
        def write(old,new):
            if new['source']['outcome']=='ACK':raise OSError()
            real(old,new)
        self.j.write=write;self.cycle();self.assertEqual(self.j.value['source']['outcome'],'RESERVED');self.engine.assert_called_once_with('UNAVAILABLE')
    def test_clock_reversal_preserves_legacy(self):
        self.cycle();self.cycle(99);self.assertEqual(self.source.call_count,1);self.engine.assert_called_with('UNAVAILABLE')
    def test_missed_slots_no_catchup(self):
        self.cycle();self.cycle(105);self.assertEqual(self.source.call_count,2);self.assertEqual(self.j.value['source']['epoch'],self.epoch)
    def test_wrong_ack_never_evaluated(self):
        self.source.side_effect=None;self.source.return_value=dict(result='ACK',epoch=uid(),batch_sha256='a'*64,completed_requests=6)
        self.cycle();self.assertEqual(self.j.value['source']['outcome'],'RESERVED');self.engine.assert_called_with('UNAVAILABLE')
    def test_engine_failure_not_retried(self):
        self.engine.return_value=1;self.assertEqual(self.cycle()['result'],'PE75_ENGINE_UNCONFIRMED');self.engine.assert_called_once()
    def test_real_private_journal_and_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'journal';p.write_bytes(canonical(empty()));p.chmod(0o600)
            j=c.Journal(p);value=dict(empty(),last_cycle_slot=1);j.write(empty(),value);self.assertEqual(j.read(),value)
            with self.assertRaises(PolicyError):j.write(empty(),value)
            lock=Path(tmp)/'lock';lock.touch(mode=0o600)
            with c.cycle_lock(lock) as first:
                self.assertIsNotNone(first)
                with c.cycle_lock(lock) as second:self.assertIsNone(second)
            p.unlink()
            with self.assertRaises(OSError):j.read()

class Receipt(unittest.TestCase):
    def test_exact_batch_and_old_batch_rejected(self):
        p,rows,_=fixture.run();_,other,_=fixture.run(at=60)
        with patch.multiple(local,MAPPING=p['source_definitions'][fixture.n.SOURCE]['mapping_sha256'],TARGET=digest(fixture.A.key),PEER=digest(fixture.B.key),COHORT=frozenset((digest(fixture.A.key),digest(fixture.B.key)))):
            mark=r.batch_digest(rows)
            self.assertEqual(r.acknowledged_rows(dict(schema_version='1.0',observations=rows[::-1]),mark),rows[::-1])
            with self.assertRaises(PolicyError):r.acknowledged_rows(dict(schema_version='1.0',observations=other),mark)
    def test_epoch_capacity_no_silent_eviction(self):
        epoch=uid();retired=[uid() for _ in range(16)]
        state=dict(evaluations={'a':dict(machine=dict(sources={fixture.n.SOURCE:dict(source_epoch=epoch,retired_epochs=retired)}))})
        r.epoch_admissible(state,epoch)
        for denied in (uid(),retired[0]):
            with self.assertRaises(PolicyError):r.epoch_admissible(state,denied)

class EngineBoundary(unittest.TestCase):
    def test_actual_entry_never_uses_unconfirmed_snapshot_or_notifies(self):
        import ast
        from datetime import datetime,timezone
        from unittest.mock import MagicMock
        from hioc.availability_incidents import empty_state
        path=Path(__file__).resolve().parents[1]/'pi4/bin/hioc-incident-engine-v2.py'
        tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='pe7_main')
        p,rows,_=fixture.run();config=dict(enabled=True,policy_profiles={},notifications_enabled=True)
        engine=MagicMock();engine.read.return_value=empty_state();store=MagicMock()
        store.read_bytes.side_effect=lambda path:canonical(config if path.name=='pe7_availability.json' else dict(schema_version='1.0',observations=rows))
        driver=Mock(return_value={'projection':{'total_case_count':0}});legacy=Mock(return_value=0)
        active=Mock();active.read_bytes.return_value=b'{"status":"none"}'
        # The local scratch checkout intentionally omits legacy mqtt.py; inject
        # transport type only. No socket, actual dispatcher or publication used.
        import sys,types
        mqtt=types.ModuleType('hioc.mqtt');mqtt.BoundedNotificationTransport=Mock(side_effect=AssertionError('notification construction forbidden'))
        env=dict(Path=Path,HIOC_HOME=Path('/fixture'),STATE_DIR=Path('/fixture/state'),ACTIVE_FILE=active,main=legacy,cfg=lambda:{},run_availability_cycle=driver,datetime=datetime,timezone=timezone,sys=sys,json=json)
        exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),env)
        with patch('hioc.asset_policy.PolicyStore',return_value=store),patch('hioc.asset_policy.PolicyService'),patch('hioc.availability_incidents.EngineState',return_value=engine),patch.dict(sys.modules,{'hioc.mqtt':mqtt}),patch.multiple(local,MAPPING=p['source_definitions'][fixture.n.SOURCE]['mapping_sha256'],TARGET=digest(fixture.A.key),PEER=digest(fixture.B.key),COHORT=frozenset((digest(fixture.A.key),digest(fixture.B.key)))):
            for mark,expected in [('UNAVAILABLE',[]),('b'*64,[]),(r.batch_digest(rows),rows)]:
                self.assertEqual(env['pe7_main'](recurring_receipt=mark),0)
                self.assertEqual(driver.call_args.args[3],expected)
                self.assertIsNone(driver.call_args.kwargs['transport']);self.assertFalse(driver.call_args.kwargs['operator_enabled']())
            self.assertEqual(legacy.call_count,3)
            mqtt.BoundedNotificationTransport.assert_not_called()

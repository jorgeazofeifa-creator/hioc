"""Focused PE-7.4 T06/T07 regression: no pre-resume evidence counts."""
import unittest
from hioc.availability import evaluate, evaluation_snapshot
from hioc.availability_incidents import apply_evaluation, empty_state, validate_state
from hioc.availability_contract import digest
from test_pe7_evaluation import at, profile, policy, observation, ID


class ResumeEvidence(unittest.TestCase):
    def setUp(self):
        self.state=empty_state()
        self.key=digest(['pe7_expected_availability',ID])

    def step(self, second, enabled, revision, rows, changed):
        p=policy(enabled,revision)
        case=self.state['cases'].get(self.key)
        prev=self.state['evaluations'].get(ID)
        result=evaluate(p,'strong',profile(),rows,prev['machine'] if prev else None,at(second),
            case_open=bool(case and case['lifecycle']!='resolved'),policy_changed_at=at(changed))
        self.state=apply_evaluation(self.state,p,result)
        self.state['evaluations'][ID]=evaluation_snapshot(p,result,profile(),rows)
        validate_state(self.state)
        return result

    def test_suspended_episode_requires_two_new_post_resume_positives(self):
        self.step(0,True,1,[observation(0)],0)
        self.step(12,True,1,[observation(12)],0)
        self.step(15,True,1,[observation(15,'POSITIVE')],0)
        case=self.state['cases'][self.key]
        episode=case['incident_id']
        event=case['events'][0]
        self.assertEqual(case['lifecycle'],'recovering')
        off=self.step(16,False,2,[observation(15,'POSITIVE')],16)
        self.assertEqual(off['availability_state'],'NOT_MONITORED')
        self.assertEqual(self.state['cases'][self.key]['suppression_reason'],'OPERATOR_DISABLED')
        self.assertEqual(self.state['outbox'][event]['state'],'CANCELLED')
        # Both an already counted sample and an unseen pre-save sample must fail.
        for now,sample in [(18,15),(19,17)]:
            resumed=self.step(now,True,3,[observation(sample,'POSITIVE')],18)
            self.assertEqual(resumed['availability_state'],'UNKNOWN')
            self.assertEqual(resumed['state']['positive_count'],0)
            self.assertEqual(self.state['cases'][self.key]['incident_id'],episode)
            self.assertEqual(len(self.state['outbox']),1)
        # A valid report after the last failed evaluation begins recovery.
        first=self.step(21,True,3,[observation(20,'POSITIVE')],18)
        self.assertEqual(first['availability_state'],'RECOVERING')
        self.assertEqual(first['state']['positive_count'],1)
        duplicate=self.step(22,True,3,[observation(20,'POSITIVE')],18)
        self.assertEqual(duplicate['state']['positive_count'],1)
        second=self.step(24,True,3,[observation(23,'POSITIVE')],18)
        self.assertEqual(second['availability_state'],'AVAILABLE')
        self.assertEqual(self.state['cases'][self.key]['lifecycle'],'resolved')
        self.assertEqual(self.state['cases'][self.key]['incident_id'],episode)
        self.assertEqual(len(self.state['outbox']),2)
        self.assertEqual(self.state['outbox'][event]['state'],'CANCELLED')

    def test_healthy_reenable_keeps_existing_t03_fresh_sample_semantics(self):
        self.step(0,False,1,[],0)
        on=self.step(12,True,2,[observation(11,'POSITIVE')],12)
        self.assertEqual(on['availability_state'],'AVAILABLE')
        self.assertEqual(self.state['cases'],{})

    def test_engine_uses_persisted_save_timestamp(self):
        import ast
        import tempfile
        from pathlib import Path
        from hioc import assets
        from hioc.asset_policy import PolicyStore,PolicyService
        from hioc.availability_incidents import EngineState
        from test_assets_schema import store
        import hashlib
        path=Path(__file__).resolve().parents[1]/'pi4/bin/hioc-incident-engine-v2.py'
        # Execute the exact engine cycle definition without loading legacy MQTT
        # startup dependencies. Only temporary policy and engine files exist.
        parsed=ast.parse(path.read_text())
        node=next(n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name=='run_availability_cycle')
        ns={};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns)
        with tempfile.TemporaryDirectory() as d:
            home=Path(d);st=PolicyStore(home,lock_path=home/'asset.lock')
            st.ensure_directories();st.inventory_context=lambda _:('available',set())
            raw=assets.serialize_store(store({}));st.store_path.write_bytes(raw);st.store_path.chmod(0o600)
            service=PolicyService(st,lambda _:'strong')
            st.timestamp=lambda:at(0)
            current=service.migrate(hashlib.sha256(raw).hexdigest(),writers_stopped=True)
            def save(enabled,second):
                nonlocal current
                st.timestamp=lambda:at(second)
                rec=current['assets'].get(ID)
                service.set_policy_local(ID,{'expected_availability':enabled},current['store_epoch'],
                    current['store_revision'],rec['revision'] if rec else None)
                current=st.load_store()
            engine=EngineState(home/'engine.json',home/'incident.lock')
            with engine.transaction():engine.initialize_explicitly()
            def cycle(second,rows):
                output=ns['run_availability_cycle'](service,engine,{ID:profile()},rows,at(second),
                    operator_enabled=lambda:False,clock=lambda:at(second))
                self.assertEqual(output['outcomes'],{})
                with engine.transaction():return engine.read()
            save(True,0);cycle(0,[observation(0)])
            active=cycle(12,[observation(12)])
            self.assertEqual(active['cases'][self.key]['lifecycle'],'active')
            save(False,13);cycle(14,[])
            save(True,17)
            # An actual persisted ON timestamp is later than the OFF evaluation.
            held=cycle(18,[observation(16,'POSITIVE')])
            self.assertEqual(held['evaluations'][ID]['evaluation']['availability_state'],'UNKNOWN')
            self.assertEqual(held['evaluations'][ID]['machine']['positive_count'],0)
            self.assertEqual(held['cases'][self.key]['incident_id'],active['cases'][self.key]['incident_id'])


if __name__=='__main__':unittest.main()

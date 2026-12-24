"""Third session binding, no approval prompts and local-only Tuya health checks."""
import copy
import json
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
from test_pe74_bounded_prepare import load

r=load('pe74_session_v3_fixture','tools/pe74_operator_session_v3.py')
A='light.tuya_fixture_a'
B='switch.tuya_fixture_b'
C='sensor.tuya_fixture_c'
registry={'entities':[{'ei':A,'pl':'tuya','en':'private label'},
                      {'ei':B,'pl':'tuya'},{'ei':C,'pl':'tuya'},
                      {'ei':'light.unrelated','pl':'hue'}]}

def states(a='on',b='off',c='unavailable'):
    return [{'entity_id':e,'state':s,'attributes':{'private':'not retained'}}
            for e,s in ((A,a),(B,b),(C,c),('light.unrelated','on'))]

class TestV3Session(unittest.TestCase):
    def test_tuya_baseline_projection_private_and_normal_state_changes(self):
        first=r.tuya_projection(registry,states(),True)
        second=r.tuya_projection(registry,states('off','on','unavailable'),True)
        self.assertEqual(first,second)
        self.assertEqual(r.health_summary(second,first)['tuya_available'],2)
        self.assertTrue(r.health_summary(second,first)['recovered'])
        raw=json.dumps(first)
        for secret in (A,B,C,'private','unrelated','unavailable'):
            self.assertNotIn(secret,raw)

    def test_tuya_recovery_must_restore_actual_prior_available_entities(self):
        base=r.tuya_projection(registry,states(),True)
        lost=r.tuya_projection(registry,states('unavailable','off','on'),True)
        summary=r.health_summary(lost,base)
        self.assertFalse(summary['recovered'])
        self.assertEqual(summary['baseline_available_not_recovered'],1)
        missing=r.tuya_projection(registry,states()[:1],True)
        self.assertFalse(r.health_summary(missing,base)['recovered'])
        self.assertFalse(r.health_summary(base|{'component_loaded':False},base)['recovered'])
        self.assertFalse(r.health_summary(r.tuya_projection({'entities':registry['entities'][1:]},states(),True),base)['recovered'])

    def test_disabled_state_and_tuya_health_independent(self):
        base=r.tuya_projection(registry,states(),True)
        healthy=dict(operator_confirmed=True,core_ready=True,tuya_health=r.health_summary(base,base),error=None)
        bad=healthy|{'tuya_health':r.health_summary(r.tuya_projection(registry,states('unavailable','unavailable'),True),base)}
        c=NS(private=lambda *_:(None,None,None,object()))
        with patch.object(r,'STARTUP_ATTEMPTS',2),patch.object(r.time,'sleep'),patch.object(r,'public'),patch.object(r,'operator_snapshot',side_effect=[(bad,None),(healthy,base)]):
            value=r.wait_ha(c,None,None,False,base)
            self.assertTrue(value['ready']);self.assertEqual(value['attempts'],2)
            self.assertEqual(value['error_counts'],{'TUYA_BASELINE_RECOVERY_PENDING':1})
        with patch.object(r,'STARTUP_ATTEMPTS',1),patch.object(r,'public'),patch.object(r,'operator_snapshot',return_value=(bad,None)):
            value=r.wait_ha(c,None,None,False,base)
            self.assertFalse(value['ready']);self.assertTrue(value['last']['operator_confirmed'])
        with patch.object(r,'STARTUP_ATTEMPTS',1),patch.object(r,'public'),patch.object(r,'operator_snapshot',side_effect=r.Stop('ACTUAL_TEST_FAILURE')):
            value=r.wait_ha(c,None,None,True,base)
            self.assertFalse(value['ready']);self.assertIsNone(value['last'])
            self.assertEqual(value['error_counts'],{'ACTUAL_TEST_FAILURE':1})

    def test_prior_empty_session_required(self):
        prior=dict(result='BOUNDED_CREATION_INCOMPLETE',listener_active=False,asset_count=0,store_revision=1,
            store_sha256=r.INITIAL_STORE_SHA,creation_receipts=[],recurring_activation=False,historical_p_gap_preserved=True,
            protection_disposition='INDEPENDENT_REVIEW_REQUIRED')
        r.verify_prior_pi3(prior)
        for change in ({'asset_count':1},{'listener_active':True},{'historical_p_gap_preserved':False},{'store_sha256':'bad'}):
            with self.assertRaises(r.Stop):r.verify_prior_pi3(prior|change)

    def test_fixed_receipt_must_preserve_disabled_prior_attempt(self):
        fixed=dict(result='NATIVE_YAML_DEFECT_REPRODUCED_FIX_DELIVERED_DISABLED',old_sha256=r.HA_OLD_SOURCE,
            backup_sha256=r.HA_OLD_SOURCE,new_sha256=r.HA_FIXED_SOURCE,configuration_sha256=r.HA_BEFORE,
            native_proof_sha256=r.HA_FIX_PROOF,restart_attempted=False,live_services_registered=False,recurring_activation=False)
        prior=dict(result='HA_SESSION_RESTORED_DISABLED',configuration_restored=True,activation_confirmed=False,
            configuration_sha256=r.HA_BEFORE,recurring_activation=False)
        r.check_fix_receipt(fixed,prior)
        with self.assertRaises(r.Stop):r.check_fix_receipt(fixed|{'new_sha256':'wrong'},prior)
        with self.assertRaises(r.Stop):r.check_fix_receipt(fixed,prior|{'activation_confirmed':True})

    def test_distinct_intent_uses_exact_retained_include(self):
        before=b'default_config:\n'
        with patch.object(r,'HA_BEFORE',r.sha(before)):
            active=r.activated_config(before,'hioc_pe73_0123456789abcdef')
        self.assertIn(b'operator session v3',active)
        self.assertIn(b'operator-session-v1-ha.json',active)
        self.assertEqual(r.PREFIX,'operator-session-v3-')
        self.assertNotEqual(r.HA_TX,r.HA_PRIOR_TX)

    def test_only_two_fixed_additional_read_commands_and_no_raw_states_in_report(self):
        import contextlib
        calls=[]
        class API:
            def __init__(self,*args,**kwargs):pass
            def call(self,v):
                calls.append(v['type'])
                if v['type']=='get_services':return {'hioc_operator':{n:{} for n in r.SERVICES}}
                return {'components':['hioc_operator','tuya'],'state':'RUNNING'}
            def _request(self,kind,fields):
                calls.append(kind);self.assert_empty(fields)
                return registry if kind=='config/entity_registry/list_for_display' else states()
            def assert_empty(self,fields):
                if fields:raise AssertionError('unexpected fields')
        @contextlib.contextmanager
        def proxy():yield NS(deadline=None)
        report,data=r.operator_snapshot(NS(authenticated_proxy=proxy,DeliveryAPI=API),object(),True)
        self.assertTrue(report['operator_confirmed'])
        self.assertEqual(calls,['get_services','get_config','config/entity_registry/list_for_display','get_states'])
        self.assertNotIn(A,json.dumps(report));self.assertNotIn('private label',json.dumps(data))

    def test_editor_receipts_must_match_disabled_delivery(self):
        v2=dict(result='HA_SESSION_RESTORED_DISABLED',activation_confirmed=True,
            configuration_restored=True,configuration_sha256=r.HA_BEFORE,operator_disabled_confirmed=True,
            restoration_error=None,recurring_activation=False,observation_enabled=False,notifications_enabled=False,
            fix_receipt_sha256=r.HA_FIX_RECEIPT,restoration_observation={'ready':True})
        editor=dict(result='ASSET_EDITOR_FIX_DELIVERED_DISABLED',old_sha256=r.HA_EDITOR_OLD,
            backup_sha256=r.HA_EDITOR_OLD,new_sha256=r.HA_EDITOR_NEW,configuration_sha256=r.HA_BEFORE,
            session_receipt_sha256=r.HA_V2_RECEIPT,route_verified=True,restart_attempted=False,
            recurring_activation=False,production_mutated=True)
        r.check_editor_receipts(v2,editor)
        for change in ({'route_verified':False},{'restart_attempted':True},{'session_receipt_sha256':'bad'},
                       {'new_sha256':'bad'},{'backup_sha256':'bad'}):
            with self.assertRaises(r.Stop):r.check_editor_receipts(v2,editor|change)
        for change in ({'operator_disabled_confirmed':False},{'restoration_observation':{'ready':False}},
                       {'configuration_restored':False},{'recurring_activation':True}):
            with self.assertRaises(r.Stop):r.check_editor_receipts(v2|change,editor)

    def test_editor_payload_guard_pins_new_file_not_original(self):
        manifest={r.HA_EDITOR_FILE:(r.HA_EDITOR_OLD,'old'),r.HA_OPERATOR_FILE:('old','old'),'another':('third','old')}
        fs=NS(read=lambda path,mode:path.encode())
        b=NS(d=NS(FILES={r.HA_EDITOR_FILE:'newjs',r.HA_OPERATOR_FILE:'newpy','another':'third'},MANIFEST=manifest))
        with patch.object(r,'sha',side_effect=lambda v:v.decode()),patch.object(r,'HA_EDITOR_NEW','newjs'),patch.object(r,'HA_FIXED_SOURCE','newpy'):
            r.verify_ha_payloads(b,fs)
            b.d.FILES[r.HA_EDITOR_FILE]='old'
            with self.assertRaises(r.Stop):r.verify_ha_payloads(b,fs)

    def test_enter_ends_window_no_typed_confirmation(self):
        import io
        for text,expected in [('\n','DONE'),('STOP\n','STOP'),('','TTY_EOF')]:
            tty=io.StringIO(text)
            with patch('builtins.open',return_value=tty),patch.object(r.select,'select',return_value=([tty],[],[])):
                self.assertEqual(r.wait_tty(15,'test'),expected)
        with patch('builtins.open',side_effect=KeyboardInterrupt):
            self.assertEqual(r.wait_tty(15,'test'),'STOP')
        self.assertFalse(hasattr(r,'confirm'))

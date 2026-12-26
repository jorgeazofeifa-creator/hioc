import contextlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import tempfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pe75_notify',ROOT/'tools/pe75_notification_session.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class NotificationScope(unittest.TestCase):
    def test_exact_pending_event_only(self):
        old={'old':{'state':'CANCELLED','grant':None}}
        new={**old,'start':{'state':'PENDING_AUTHORIZATION','event':{'event_kind':'OUTAGE_STARTED'},'grant':None}}
        m.expected_events(old,new,'start','OUTAGE_STARTED')
        for bad in ({**new,'another':new['start']},{**new,'old':{'state':'AUTHORIZED'}},old):
            with self.assertRaises(m.Stop):m.expected_events(old,bad,'start','OUTAGE_STARTED')
        with self.assertRaises(m.Stop):m.expected_events(old,new,'start','OUTAGE_RECOVERED')
        m.expected_events(old,old,None,None)
    def test_receiver_only_config_exact_prefix(self):
        original=b'default_config:\n'
        with patch.object(m,'HA_CONFIG',m.sha(original)):
            active=m.ha_config(original)
            self.assertTrue(active.startswith(original))
            self.assertIn(b'notifications:\n    enabled: true',active)
            self.assertNotIn(b'operator:\n    enabled: true',active)
            self.assertNotIn(b'observations:',active)
            with self.assertRaises(m.Stop):m.ha_config(original+b'x: 1\n')
    def test_helper_exact_single_service_and_readback(self):
        frames=[]
        proxy=NS(authenticated=True,counter=0,_frame=lambda kind,raw:frames.append(json.loads(raw)),_receive=lambda:dict(id=1,type='result',success=True))
        @contextlib.contextmanager
        def auth():yield proxy
        with patch.object(m,'ha_observe',side_effect=[({'helper':'off'},None),({'helper':'on'},None)]):
            m.helper_set(NS(authenticated_proxy=auth),None,None,'off','on')
        self.assertEqual(frames,[dict(id=1,type='call_service',domain='input_boolean',service='turn_on',service_data={},target={'entity_id':m.HELPER})])
        with patch.object(m,'ha_observe',return_value=({'helper':'off'},None)):
            with self.assertRaises(m.Stop):m.helper_set(NS(authenticated_proxy=auth),None,None,'on','off')
        self.assertEqual(len(frames),1)
    def test_receiver_ledger_only_expected_schema(self):
        import os
        if os.getuid()!=0:self.skipTest('native storage fixture needs root owner')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'.storage').mkdir();fs=NS(_root=d)
            self.assertEqual(m.ledger(fs),{})
            path=root/'.storage/hioc_operator.pe7_notification_receipts'
            events={'a'*64:{'sha256':'b'*64,'state':'TRANSPORT_ACCEPTED'}}
            path.write_text(json.dumps(dict(key=path.name,version=1,data=dict(schema_version='1.0',events=events))))
            self.assertEqual(m.ledger(fs),events)
            path.chmod(0o666)
            with self.assertRaises(m.Stop):m.ledger(fs)

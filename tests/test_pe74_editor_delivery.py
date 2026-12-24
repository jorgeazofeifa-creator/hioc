"""Local guard checks; no actual PI5 filesystem, network, or HA calls."""
import importlib.util
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

p=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("editor_delivery",p/"tools/pe74_editor_delivery.py")
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)

class EditorDelivery(unittest.TestCase):
    def receipt(self):
        return dict(result='HA_SESSION_RESTORED_DISABLED',configuration_restored=True,
            configuration_sha256=d.CONFIG,operator_disabled_confirmed=True,recurring_activation=False,
            observation_enabled=False,notifications_enabled=False,fix_receipt_sha256=d.FIX_RECEIPT,
            restoration_error=None,restoration_observation={'ready':True})
    def test_receipt_gate(self):
        raw=d.canon(self.receipt())
        self.assertEqual(d.verify_receipt(raw,d.sha(raw)),self.receipt())
        with self.assertRaises(d.Stop):d.verify_receipt(raw,'0'*64)
    def test_incomplete_restoration_fails_closed(self):
        for key,value in [('result','HA_RESTORATION_REVIEW_REQUIRED'),('configuration_restored',False),
            ('operator_disabled_confirmed',False),('recurring_activation',True),('restoration_error','FAIL'),
            ('restoration_observation',{'ready':False}),('fix_receipt_sha256','0'*64)]:
            v=self.receipt();v[key]=value;raw=d.canon(v)
            with self.subTest(key=key),self.assertRaises(d.Stop):d.verify_receipt(raw,d.sha(raw))
    def test_pinned_candidate(self):
        raw=(p/d.SOURCE).read_bytes()
        self.assertEqual(d.sha(raw),d.NEW)
        with patch.object(d.urllib.request,'build_opener') as opener:
            with self.assertRaises(d.Stop):d.candidate('not-a-blob')
            opener.assert_not_called()
if __name__=='__main__':unittest.main()

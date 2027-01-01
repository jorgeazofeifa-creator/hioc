"""Isolated qualification window controls; no actual cron or production writes."""
import contextlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch,Mock
spec=importlib.util.spec_from_file_location('qual',Path(__file__).resolve().parents[1]/'tools/pe75_recurring_qualification.py')
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)

class Qualification(unittest.TestCase):
    def setUp(self):
        self.line=b'* * * * * flock -n /tmp/hioc-incident-engine.lock /usr/bin/python3 '+str(q.ENGINE).encode()+b' >> /tmp/legacy.log 2>&1'
        self.original=b'# preserved comment\nMAILTO=""\n'+self.line+b'\n*/5 * * * * true\n'
        p=patch.multiple(q,CRON_SHA=q.sha(self.original),LINE_SHA=q.sha(self.line))
        p.start();self.addCleanup(p.stop)
    def test_exact_single_replacement_and_other_lines_preserved(self):
        expected=self.original.replace(self.line,q.cron_line())
        self.assertEqual(q.replace_line(self.original),expected)
        self.assertNotIn(self.line,expected)
        with self.assertRaises(q.Stop):q.replace_line(self.original+b'\n')
    def test_multiple_incident_lines_fail(self):
        raw=self.original+self.line+b'\n'
        with patch.object(q,'CRON_SHA',q.sha(raw)),self.assertRaises(q.Stop):q.replace_line(raw)
    def test_window_exact_three_slots_and_expiry(self):
        w=dict(first=10,last=12,boot='same',expires_monotonic_ns=200)
        self.assertEqual(q.window_action(w,9,'same',100),'EARLY')
        for n in range(10,13):self.assertEqual(q.window_action(w,n,'same',100),'RUN')
        self.assertEqual(q.window_action(w,13,'same',100),'EXPIRED')
        self.assertEqual(q.window_action(w,11,'same',200),'EXPIRED')
        self.assertEqual(q.window_action(w,11,'other',100),'EXPIRED')
    def test_only_ack_and_confirmed_current_evaluation(self):
        a=dict(result='PE75_CYCLE_FINISHED',source='ACK',engine=0,receipt_sha256='x')
        b=dict(result='evaluated',current_receipt_matched=True,notifications_enabled=False)
        emit=lambda *r:b'\n'.join(json.dumps(v).encode() for v in r)
        self.assertEqual(q.outcome(emit(a,b)),'x')
        for case in (emit(a),emit(a,dict(b,current_receipt_matched=False)),emit(a,dict(b,notifications_enabled=True)),emit(dict(a,source='NO_SUBMISSION'),b),emit(a,a,b)):
            with self.assertRaises(q.Stop):q.outcome(case)
    def test_series_identity_cadence_and_distinct_samples(self):
        rows=[dict(slot=i,epoch='epoch',boot='boot',start_ns=i*60_000_000_000,sample_ids=[f'{i}a',f'{i}b']) for i in range(10,13)]
        window=dict(first=10,last=12)
        self.assertTrue(q.validate_series(rows,window))
        for bad in (rows[:2],rows[:2]+[dict(rows[2],epoch='other')],rows[:2]+[dict(rows[2],sample_ids=rows[1]['sample_ids'])],rows[:2]+[dict(rows[2],start_ns=rows[1]['start_ns']+30_000_000_000)]):
            with self.assertRaises(q.Stop):q.validate_series(bad,window)
    def test_rollback_exact_preserves_external_cron_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);c=root/'control';c.mkdir();cfg=root/'config';gate=c/'activation.json'
            original=self.original
            with patch.multiple(q,CONTROL=c,CONFIG=cfg):
                replacement=q.replace_line(original)
                (c/'cron.before').write_bytes(original);(c/'cron.qualification').write_bytes(replacement)
                for outside in (False,True):
                    gate.write_bytes(q.canonical(q.GATE));settings=b'fixture';cfg.write_bytes(settings)
                    actual=[replacement if not outside else b'external edit']
                    def install(before,after):self.assertEqual(actual[0],before);actual[0]=after
                    with patch.multiple(q,read=lambda p:Path(p).read_bytes(),lock=lambda _:contextlib.nullcontext(),cron=lambda:actual[0],install_cron=install,ENGINE_CONFIG_SHA=q.sha(settings),port_clear=lambda:True):
                        if outside:
                            with self.assertRaisesRegex(q.Stop,'CRON_EXTERNAL_CHANGE'):q.rollback()
                            self.assertEqual(actual[0],b'external edit')
                        else:
                            self.assertTrue(q.rollback());self.assertEqual(actual[0],original)
                        self.assertFalse(gate.exists());self.assertFalse(cfg.exists())

if __name__=='__main__':unittest.main()

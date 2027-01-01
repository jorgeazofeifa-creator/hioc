"""Retained capture and scope classifier checks, no actual production read."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

spec=importlib.util.spec_from_file_location('review',Path(__file__).resolve().parents[1]/'tools/pe75_natural_cycle_review.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
ev=SimpleNamespace(_authority=lambda k,o:(o,None,None,None),_flatten=lambda v:v,_pe5_endpoint_observation=lambda v:{'security_status':'PASS'})
def obj(fp):return SimpleNamespace(fp=fp)
file=(1,2,0o100600,1000,1000,1,10,1,1)
directory=(1,2,0o40700,1000,1000,2,4096,1,1)
def change(fp,index,value):
    x=list(fp);x[index]=value;return tuple(x)
class Review(unittest.TestCase):
    def test_immutable_change_not_authorized(self):
        for cat,path in [('code','/x'),('schedule','/y'),('user_crontab','@user_crontab'),('producer_state',str(r.ROOT/'state/inventory/assets.json'))]:
            self.assertEqual(r.classify((cat,path),obj(file),obj(change(file,8,2)),ev)['disposition'],'UNEXPECTED_PROTECTED_CHANGE')
    def test_exact_window_scope_and_absence(self):
        key=('configuration',str(r.CONTROL/'backend.json'))
        self.assertEqual(r.classify(key,None,obj(file),ev)['disposition'],'WINDOW_ARTIFACT_METADATA_CORROBORATED')
        self.assertEqual(r.classify(('configuration',str(r.CONTROL/'activation.json')),None,obj(None),ev)['disposition'],'WINDOW_ABSENCE_CORROBORATED')
        self.assertEqual(r.classify(('configuration',str(r.CONTROL/'arbitrary.json')),None,obj(file),ev)['disposition'],'UNADJUDICATED_EXCEPTION')
    def test_compatible_incident_metadata_not_writer_proof(self):
        row=r.classify(('producer_state',str(r.ROOT/'state/incidents/pe7.json')),obj(file),obj(change(file,1,3)),ev)
        self.assertEqual(row['disposition'],'INCIDENT_WRITER_METADATA_COMPATIBLE')
        self.assertFalse(row['writer_attribution_inferred'])
        self.assertEqual(r.classify(('producer_state','/unknown'),obj(file),obj(change(file,3,0)),ev)['disposition'],'UNADJUDICATED_EXCEPTION')
    def test_capture_digest_and_part_binding(self):
        value={'fixture':'test'};raw=r.canonical(value);sha=r.sha(raw)
        files={'before.json':r.canonical(dict(parts=[dict(name='before.part-00',sha256=sha)],sha256=sha,size=len(raw))),'before.part-00':raw}
        self.assertEqual(r.retained_capture(lambda p:files[p.name],'before',sha,ev)._objects,value)
        files['before.part-00']=raw+b' '
        with self.assertRaises(r.Stop):r.retained_capture(lambda p:files[p.name],'before',sha,ev)
if __name__=='__main__':unittest.main()

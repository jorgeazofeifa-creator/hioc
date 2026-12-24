import json
import unittest
from test_pe74_bounded_prepare import load

r=load('pe74_diagnosis_fixture','tools/pe74_operator_diagnosis.py')

class TestOperatorDiagnosis(unittest.TestCase):
    def test_native_helper_compiles(self):
        compile(r.CORE_HELPER,'core-helper','exec')
        self.assertIn('service_registration_attempted',r.CORE_HELPER)

    def test_domain_scoped_logs_and_no_private_export(self):
        log=b'''2026-12-24 04:54:01 ERROR [homeassistant.setup] Error during setup of component hioc_operator
Traceback (most recent call last):
  File "/config/custom_components/hioc_operator/__init__.py", line 245
homeassistant.exceptions.HomeAssistantError: HIOC trust configuration unavailable
2026-12-24 04:54:02 ERROR [other] PermissionError secret-other
'''
        result=r.classify(log)
        for k in ('setup_failed','trust_failed','homeassistant_exception'):
            self.assertIn(k,result['matched_categories'])
        self.assertNotIn('permission_exception',result['matched_categories'])
        self.assertNotIn('/config',json.dumps(result))
        self.assertNotIn('secret-other',json.dumps(result))
    def test_yaml_setup_categories(self):
        result=r.classify(b'''2026-12-24 04:54:01 WARNING [homeassistant.config] Integration hioc_operator does not support YAML configuration
2026-12-24 04:54:01 INFO [homeassistant.setup] Setting up hioc_operator
2026-12-24 04:54:01 INFO [homeassistant.setup] Setup of domain hioc_operator took 0.01 seconds
''')
        self.assertIn('yaml_not_supported',result['matched_categories'])
        self.assertIn('setup_started',result['matched_categories'])
        self.assertIn('setup_completed',result['matched_categories'])
    def test_unrelated_records_not_reported(self):
        self.assertEqual(r.classify(b'2026-12-24 04:54:01 ERROR unrelated ImportError private-data'),{'domain_mentions':0,'matched_categories':{}})

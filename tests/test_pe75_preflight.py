"""Read-only preflight projections tested without invoking host commands."""
import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('preflight',Path(__file__).resolve().parents[1]/'tools/pe75_operational_preflight.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)

class TestPreflight(unittest.TestCase):
    def test_exact_schedule_no_command_disclosure(self):
        row=b'*/1 * * * * flock -n /tmp/hioc-incident-engine.lock /home/jazofv1/hioc/pi4/bin/hioc-incident-engine-v2.py # private-value\n'
        report=p.cron_projection(row)
        self.assertEqual(report['incident_entries'][0]['line_sha256'],p.sha(row.rstrip()))
        self.assertTrue(report['incident_entries'][0]['external_flock'])
        self.assertTrue(report['incident_entries'][0]['one_minute_schedule'])
        self.assertNotIn('private-value',str(report))
    def test_other_pe7_detected_and_comments_excluded(self):
        report=p.cron_projection(b'# hioc-incident-engine-v2.py\n* * * * * hioc-availability-adapter.py\n')
        self.assertEqual(report['incident_entries'],[])
        self.assertEqual(report['other_pe7_reference_count'],1)
    def test_cfg_parser_no_shell_execution(self):
        self.assertEqual(p.config_parse(b'# not a command\nMQTT_HOST="192.0.2.1"\nMQTT_PORT=1883\n'),{'MQTT_HOST':'192.0.2.1','MQTT_PORT':'1883'})

import json
import stat
import types
import unittest
from test_pe74_bounded_prepare import load

r=load('pe74_review_fixture','tools/pe74_preparation_review.py')

class TestPreparationReview(unittest.TestCase):
    def fixture(self):
        receipt={'before':{'started_at':'2026-12-19T14:35:11.641614Z'},
                 'after':{'ended_at':'2026-12-19T14:35:19.165991Z'}}
        lo=r.ns(receipt['before']['started_at'])
        caps=[types.SimpleNamespace(_objects={}) for _ in range(2)]
        for i,name in enumerate(r.NAMES):
            key=('producer_state',str(r.HOME/name))
            for cap,mtime in zip(caps,(lo-1,lo+i+100)):
                cap._objects[key]=types.SimpleNamespace(fp=(1,i+1,stat.S_IFREG|0o644,1000,1000,1,20,mtime,mtime))
        return caps,receipt
    def test_exact_three_ordered_writes(self):
        caps,receipt=self.fixture()
        rows=r.history_fingerprints(caps,receipt)
        self.assertEqual(tuple(x['object_sha256'] for x in rows),r.IDS)
    def test_owner_change_is_not_normal_history(self):
        caps,receipt=self.fixture()
        obj=caps[1]._objects[('producer_state',str(r.HOME/r.NAMES[0]))]
        obj.fp=obj.fp[:3]+(0,)+obj.fp[4:]
        with self.assertRaises(r.Stop):r.history_fingerprints(caps,receipt)
    def test_out_of_interval_never_attributed(self):
        caps,receipt=self.fixture()
        obj=caps[1]._objects[('producer_state',str(r.HOME/r.NAMES[0]))]
        obj.fp=obj.fp[:7]+(r.ns(receipt['after']['ended_at'])+1,)*2
        with self.assertRaises(r.Stop):r.history_fingerprints(caps,receipt)
    def test_exact_cron_and_native_launch(self):
        cmd=f'/usr/bin/flock -n {r.HISTORY_LOCK} /usr/bin/python3 {r.HOME/r.HISTORY} >> /tmp/history.log 2>&1'
        line='*/5 * * * * '+cmd
        self.assertEqual(r.cron_command(line.encode()),cmd)
        with self.assertRaises(r.Stop):r.cron_command((line+'\n'+line).encode())
        event={'MESSAGE':f'(jazofv1) CMD ({cmd})','__REALTIME_TIMESTAMP':'1234567'}
        raw=json.dumps(event).encode()
        self.assertEqual(r.launch_matches(raw,cmd,1234567000,1234567000),[1234567000])
        self.assertEqual(r.launch_matches(raw,cmd,0,1000),[])
        self.assertEqual(r.launch_matches(raw,cmd+' x',0,10**12),[])

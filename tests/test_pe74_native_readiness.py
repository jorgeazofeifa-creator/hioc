import datetime
import unittest
from test_pe74_bounded_prepare import load

r=load('pe74_native_readiness_fixture','tools/pe74_native_readiness.py')

class TestNativeReadiness(unittest.TestCase):
    def test_sampling_window_excludes_old_future_or_duplicate(self):
        a,b=[w//10**9 for w in r.WRITES]
        raw=('timestamp,test_metric\n'+r.iso(a-12)+',70\n'+r.iso(b-11)+',50\n'+
             r.iso(b+1)+',90\n'+r.iso(a-46)+',91\n').encode()
        self.assertEqual(r.matches(raw),[[a-12],[b-11]])
        self.assertEqual(r.matches(raw+(r.iso(a-12)+',12\n').encode())[0],[a-12,a-12])
    def test_offset_timestamp(self):
        val=datetime.datetime.fromtimestamp(r.WRITES[0]//10**9-11,datetime.timezone(datetime.timedelta(hours=-6)))
        self.assertEqual(r.stamp(val.isoformat()),r.WRITES[0]//10**9-11)
    def test_exact_ui_card_no_wrong_entity_or_duplicate(self):
        card={'type':'custom:hioc-asset-editor','inventory_entity':'sensor.hioc_inventory_devices'}
        self.assertEqual(r.card_count({'views':[{'cards':[card]}]},card),1)
        self.assertEqual(r.card_count([card,card],card),2)
        self.assertEqual(r.card_count([dict(card,inventory_entity='sensor.other')],card),0)

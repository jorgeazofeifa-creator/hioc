"""Phase 7B.1 source fixtures: no live network, privileges or production state."""
import copy
import contextlib
import importlib.util
import io
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
import hashlib
import struct
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import uuid
from unittest.mock import Mock, patch
from hioc import availability_network as n
from hioc.availability import evaluate
from hioc.availability_contract import canonical, digest, time_text
from hioc.availability_protocol import ObservationProtocol, ObservationTrust, sign


def binding(ip, mac, target=True):
    return n.Binding(ip, mac, 'dev_'+hashlib.sha1(mac.encode()).hexdigest()[:16] if target else None)


G = binding('192.0.2.1','02:00:00:00:00:01',False)
A = binding('192.0.2.2','02:00:00:00:00:02')
B = binding('192.0.2.3','02:00:00:00:00:03')
S = n.Snapshot(uuid.uuid4().hex,'test0','192.0.2.4','02:00:00:00:00:04',G,(A,B))
EPOCH = uuid.uuid4().hex
START = datetime(2026,1,1,tzinfo=timezone.utc)


def run(at=0, a=('REPLY','REPLY'), b=('REPLY','REPLY'), g=('REPLY','REPLY'), after=S, failure=False):
    now = START+timedelta(seconds=at)
    tick = [0]
    def clock():
        return now+timedelta(seconds=tick[0])
    def probe(snap, item, method, deadline):
        if failure:
            raise OSError()
        result = {A:a, B:b, G:g}[item][method=='ICMP']
        opened = clock()
        tick[0] += 3
        return dict(method=method,status=result,started=time_text(opened),finished=time_text(clock()),
                    request=digest([at,item.ip,method]))
    check = Mock(side_effect=[S,after])
    return n.assessment(S,check,EPOCH,probe_fn=probe,clock=clock,monotonic=lambda: tick[0])


class NetworkQualification(unittest.TestCase):
    def test_positive_and_exact_six_requests(self):
        p, rows, stats = run(a=('REPLY','NO_REPLY'),b=('NO_REPLY','REPLY'))
        self.assertEqual([r['evidence_kind'] for r in rows],['POSITIVE','POSITIVE'])
        self.assertEqual(stats['completed_requests'],6)
        self.assertEqual(stats['duration_seconds'],18)
        self.assertNotIn(A.mac,str(rows))
        self.assertEqual(rows[0]['observed_at'],time_text(START))
        self.assertEqual(rows[0]['valid_until'],time_text(START+timedelta(seconds=90)))

    def test_qualified_negative_requires_both_methods_and_both_controls(self):
        no = ('NO_REPLY','NO_REPLY')
        for name, a,b,g,expected in [
            ('qualified',no,('REPLY','NO_REPLY'),('NO_REPLY','REPLY'),'NEGATIVE'),
            ('peer absent',no,no,('REPLY','REPLY'),'UNKNOWN'),
            ('gateway absent',no,('REPLY','REPLY'),no,'UNKNOWN'),
            ('target conflict',('REPLY','CONFLICT'),('REPLY','REPLY'),('REPLY','REPLY'),'UNKNOWN'),
            ('peer conflict',no,('REPLY','CONFLICT'),('REPLY','REPLY'),'UNKNOWN'),
            ('gateway conflict',no,('REPLY','REPLY'),('CONFLICT','REPLY'),'UNKNOWN'),
            ('method error',('REPLY','ERROR'),('REPLY','REPLY'),('REPLY','REPLY'),'UNKNOWN'),
        ]:
            with self.subTest(name=name):
                self.assertEqual(run(a=a,b=b,g=g)[1][0]['evidence_kind'],expected)

    def test_failed_collection_and_changed_boot_never_qualify(self):
        restarted = n.Snapshot(uuid.uuid4().hex,S.interface,S.local_ip,S.local_mac,G,(A,B))
        for kwargs in [dict(failure=True),dict(after=restarted)]:
            rows = run(**kwargs)[1]
            self.assertTrue(all(r['evidence_kind']=='UNKNOWN' and r['collection_status']=='FAILED' for r in rows))

    def test_source_fixture_real_evaluator_and_no_duplicate_count(self):
        policy = dict(asset_id=A.key,store_epoch=EPOCH,revision=1,expected_availability=True)
        prior=None
        for at, methods, expect, case in [
            (0,('REPLY','REPLY'),'AVAILABLE',False),
            (61,('NO_REPLY','NO_REPLY'),'DEGRADED',False),
            (122,('NO_REPLY','NO_REPLY'),'DEGRADED',False),
            (183,('NO_REPLY','NO_REPLY'),'OFFLINE',False),
            (244,('REPLY','REPLY'),'RECOVERING',True),
            (305,('REPLY','REPLY'),'AVAILABLE',True),
        ]:
            profile,rows,_ = run(at,a=methods)
            now = time_text(START+timedelta(seconds=at+18))
            result=evaluate(policy,'strong',profile,[rows[0]],prior,now,case_open=case)
            self.assertEqual(result['availability_state'],expect)
            prior=result['state']
            replay=evaluate(policy,'strong',profile,[rows[0]],prior,now,case_open=case)['state']
            self.assertEqual(replay['negative_count'],prior['negative_count'])
            self.assertEqual(replay['positive_count'],prior['positive_count'])

    def test_unknown_freezes_and_expiration_exclusive(self):
        policy=dict(asset_id=A.key,store_epoch=EPOCH,revision=1,expected_availability=True)
        p,rows,_=run(a=('NO_REPLY','NO_REPLY'))
        prior=evaluate(policy,'strong',p,[rows[0]],None,time_text(START+timedelta(seconds=18)))['state']
        _,rows2,_=run(61,a=('NO_REPLY','NO_REPLY'),b=('NO_REPLY','NO_REPLY'))
        r=evaluate(policy,'strong',p,[rows2[0]],prior,time_text(START+timedelta(seconds=79)))
        self.assertEqual((r['availability_state'],r['state']['negative_count']),('UNKNOWN',1))
        self.assertEqual(evaluate(policy,'strong',p,[rows[0]],prior,time_text(START+timedelta(seconds=90)))['availability_state'],'STALE')

    def test_protocol_accepts_schema_only_through_existing_service_acl(self):
        p,rows,_=run()
        now=START+timedelta(seconds=19)
        secret=bytes(range(32)); issuer=uuid.uuid4().hex; peer='a'*64
        trust=ObservationTrust(issuer,'fixture',secret,peer,{A.key:{n.SOURCE},B.key:{n.SOURCE}},True)
        sink=Mock()
        proto=ObservationProtocol(sink,lambda *_:trust,lambda _:p,lambda _:'strong',lambda:now)
        payload={'observations':rows}
        path='/pe7/v1/observations'
        assertion=dict(issuer=issuer,audience='hioc.pe7.observation',key_id='fixture',
            request_id=uuid.uuid4().hex,issued_at=time_text(now),expires_at=time_text(now+timedelta(seconds=10)),
            method='POST',path=path,payload_sha256=digest(payload))
        raw=canonical(sign(assertion,payload,secret))
        self.assertEqual(proto.handle(path,raw,'b'*64)['result'],'error')
        sink.commit.assert_not_called()
        self.assertEqual(proto.handle(path,raw,peer)['result'],'observations_received')
        sink.commit.assert_called_once_with(rows)
        self.assertEqual(proto.handle(path,raw,peer)['result'],'error')
        sink.commit.assert_called_once()

    def test_inventory_lease_binding_rejects_conflicts_and_expiration(self):
        inv={'devices':[dict(id=x.key,mac=x.mac,ip=x.ip) for x in (A,B)]}
        leases='\n'.join(f'100 {x.mac} {x.ip} * *' for x in (A,B))
        self.assertEqual(n.resolve_targets(inv,leases,(A.ip,B.ip),99),(A,B))
        for data, text, now in [
            (inv,leases,100),
            (inv,leases+'\n'+leases.splitlines()[0],99),
            (inv,leases+'\n100 02:00:00:00:00:05 '+A.ip,99),
            (inv,leases+'\n100 '+A.mac+' 192.0.2.5',99),
            ({'devices':inv['devices']+[dict(id='dev_0000000000000000',ip=A.ip)]},leases,99),
            ({'devices':[dict(id=B.key,mac=A.mac,ip=A.ip),inv['devices'][1]]},leases,99),
            (inv,leases+'\nmalformed',99),
        ]:
            with self.subTest(text=text,now=now):
                with self.assertRaises(ValueError):
                    n.resolve_targets(data,text,(A.ip,B.ip),now)

    def test_packet_correlation_and_wrong_mac(self):
        local=n.mac_bytes(S.local_mac); dest=n.mac_bytes(A.mac)
        lip=n.ip_bytes(S.local_ip); dip=n.ip_bytes(A.ip)
        arp=local+dest+b'\x08\x06'+struct.pack('!HHBBH',1,0x0800,6,4,2)+dest+dip+local+lip
        token=bytes(range(20))
        self.assertEqual(n.response_status(arp,'ARP',S,A,token),'REPLY')
        self.assertEqual(n.response_status(arp[:6]+n.mac_bytes(B.mac)+arp[12:],'ARP',S,A,token),'CONFLICT')
        self.assertIsNone(n.response_status(arp[:-1]+b'\x00','ARP',S,A,token))
        request=n.request_frame('ICMP',S,A,token)
        self.assertEqual(request[:6],dest)
        self.assertEqual(n.checksum(request[14:34]),0)
        self.assertEqual(n.checksum(request[34:]),0)
        body=b'\0'*4+token
        body=body[:2]+struct.pack('!H',n.checksum(body))+body[4:]
        ip=struct.pack('!BBHHHBBH4s4s',0x45,0,20+len(body),1,0,64,1,0,dip,lip)
        ip=ip[:10]+struct.pack('!H',n.checksum(ip))+ip[12:]
        packet=local+dest+b'\x08\x00'+ip+body
        self.assertEqual(n.response_status(packet,'ICMP',S,A,token),'REPLY')
        self.assertEqual(n.response_status(packet[:6]+n.mac_bytes(B.mac)+packet[12:],'ICMP',S,A,token),'CONFLICT')
        self.assertIsNone(n.response_status(packet,'ICMP',S,A,b'a'*20))
        self.assertIsNone(n.response_status(packet[:-1]+b'\x00','ICMP',S,A,token))


    def test_actual_snapshot_reuses_inventory_validators(self):
        now=datetime.now(timezone.utc)
        inventory=dict(schema_version='1.0',updated=time_text(now-timedelta(seconds=1)),
            devices=[dict(id=x.key,mac=x.mac,ip=x.ip) for x in (A,B)],services=[],
            topology={},dependencies={},summary={})
        inputs={
            '/proc/net/route':b'Iface Destination Gateway Flags\n test0 00000000 010200C0 0003\n',
            '/proc/net/arp':f'IP address HW type Flags HW address Mask Device\n{G.ip} 0x1 0x2 {G.mac} * test0\n'.encode(),
            '/proc/sys/kernel/random/boot_id':str(uuid.UUID(S.boot)).encode(),
            '/sys/class/net/test0/address':(S.local_mac+'\n').encode(),
            'inventory':canonical(inventory),
            'leases':'\n'.join(f'0 {x.mac} {x.ip} * *' for x in (A,B)).encode()}
        iface=[dict(ifname='test0',flags=['UP','LOWER_UP'],
                    addr_info=[dict(family='inet',scope='global',local=S.local_ip,prefixlen=24)])]
        with patch.object(n,'bounded_read',side_effect=lambda path,limit:inputs[path]), \
             patch.object(n.subprocess,'run',side_effect=lambda *a, **kw:Mock(stdout=json.dumps(iface))):
            # Regression: ip -j -4 address does not necessarily include address.
            self.assertEqual(n.read_snapshot('inventory','leases',(A.ip,B.ip),'test0',G.ip),S)
            iface[0]['address']=S.local_mac
            self.assertEqual(n.read_snapshot('inventory','leases',(A.ip,B.ip),'test0',G.ip),S)
            iface[0]['address']=B.mac
            with self.assertRaisesRegex(ValueError,'INTERFACE_MAC_CONFLICT'):
                n.read_snapshot('inventory','leases',(A.ip,B.ip),'test0',G.ip)
            del iface[0]['address']
            mac_raw=inputs.pop('/sys/class/net/test0/address')
            with self.assertRaisesRegex(ValueError,'INTERFACE_UNQUALIFIED'):
                n.read_snapshot('inventory','leases',(A.ip,B.ip),'test0',G.ip)
            inputs['/sys/class/net/test0/address']=mac_raw
            inventory['updated']=time_text(now-timedelta(seconds=5401))
            inputs['inventory']=canonical(inventory)
            with self.assertRaises(ValueError):
                n.read_snapshot('inventory','leases',(A.ip,B.ip),'test0',G.ip)

    def test_snapshot_failure_receipt_is_diagnostic_and_fail_closed(self):
        probe=Mock()
        profile, rows, metrics=n.assessment(
            S, Mock(side_effect=n.PolicyError('GATEWAY_IDENTITY_UNQUALIFIED')), EPOCH,
            probe_fn=probe,clock=lambda:START,monotonic=lambda:0)
        probe.assert_not_called()
        self.assertEqual(metrics['completed_requests'],0)
        self.assertEqual(metrics['diagnostic'],'GATEWAY_IDENTITY_UNQUALIFIED')
        self.assertTrue(all(r['evidence_kind']=='UNKNOWN' for r in rows))

    def test_operator_runner_full_controlled_sequence(self):
        script=Path(__file__).resolve().parents[1]/'pi4/bin/hioc-qualify-targeted-network.py'
        spec=importlib.util.spec_from_file_location('hioc_finite_runner_test',script)
        runner=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        tick=[0]
        methods=iter([('REPLY','REPLY'),('NO_REPLY','NO_REPLY'),
                      ('NO_REPLY','NO_REPLY'),('NO_REPLY','NO_REPLY'),
                      ('REPLY','REPLY'),('REPLY','REPLY')])
        def sleep(seconds):
            tick[0]+=seconds
        def collect(*args):
            result=run(int(tick[0]),a=next(methods))
            tick[0]+=18
            return result
        def operator(_prompt):
            sleep(20)
            return ''
        fake_time=SimpleNamespace(monotonic=lambda:tick[0],sleep=sleep)
        fake_datetime=Mock()
        fake_datetime.now.side_effect=lambda *_:START+timedelta(seconds=tick[0])
        args=SimpleNamespace(target=A.ip,peer=B.ip,inventory='unused',leases='unused',
                             interface=S.interface,gateway=G.ip,target_mac=A.mac,controlled=True)
        out=io.StringIO()
        with patch.object(runner,'read_snapshot',return_value=S), \
             patch.object(runner,'assessment',side_effect=collect) as assessed, \
             patch.object(runner,'time',fake_time), patch.object(runner,'datetime',fake_datetime), \
             patch.object(runner.signal,'alarm'), patch('builtins.input',side_effect=operator) as prompts, \
             contextlib.redirect_stdout(out):
            runner.run(args)
        self.assertEqual(assessed.call_count,6)
        self.assertEqual(prompts.call_count,2)
        receipts=[json.loads(line) for line in out.getvalue().splitlines() if line.startswith('{')]
        self.assertEqual([r['states'][0] for r in receipts[1:-1]],
                         ['AVAILABLE','DEGRADED','DEGRADED','OFFLINE','RECOVERING','AVAILABLE'])
        self.assertEqual(receipts[-1]['result'],'NATIVE_CANDIDATE_PASS')
        self.assertFalse(receipts[-1]['production_mutated'])

    def test_actual_observation_store_rejects_stale_overwrite(self):
        from hioc.availability_observation import ObservationStore
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            directory=root/'state/incidents/pe7'
            directory.mkdir(parents=True,mode=0o700)
            store=ObservationStore(root,root/'.lock')
            p,old,_=run()
            _,new,_=run(61,a=('NO_REPLY','NO_REPLY'))
            store.commit(old)
            store.commit(new)
            saved=store.path.read_bytes()
            with self.assertRaises(ValueError):
                store.commit(old)
            self.assertEqual(store.path.read_bytes(),saved)
            duplicate=copy.deepcopy(new)
            duplicate[0]['sample_id']=old[0]['sample_id']
            with self.assertRaises(ValueError):
                store.commit(duplicate)
            self.assertEqual(store.path.read_bytes(),saved)
            store.commit(new)
            self.assertEqual(store.path.read_bytes(),saved)

    def test_signed_interface_rejects_wrong_meaning_and_stale_row(self):
        p,rows,_=run()
        definition=p['source_definitions'][n.SOURCE]
        now=START+timedelta(seconds=19)
        n.validate_ingress(rows[0],definition,now)
        for bad, moment in [(dict(rows[0],reason_code='GENERIC_PING_FAILURE'),now),
                            (dict(rows[0],scope='ENTITY'),now),
                            (rows[0],START+timedelta(seconds=90)),
                            (dict(rows[0],collection_status='FAILED'),now)]:
            with self.assertRaises(ValueError):
                n.validate_ingress(bad,definition,moment)

    def test_clock_jump_fails_closed(self):
        p,rows,_=n.assessment(S,lambda:S,EPOCH,probe_fn=lambda *_: (_ for _ in ()).throw(OSError()),
            clock=Mock(side_effect=[START,START+timedelta(seconds=10)]),monotonic=lambda:0)
        self.assertTrue(all(r['reason_code']=='CLOCK_OR_DEADLINE' for r in rows))


if __name__=='__main__':
    unittest.main()

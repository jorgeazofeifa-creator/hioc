"""Focused finite application-path fixture (no actual traffic or host writes)."""
import copy
from datetime import timedelta
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS

from hioc import availability_local_source as local
from hioc.availability import evaluate, evaluation_snapshot
from hioc.availability_incidents import apply_evaluation, empty_state
from hioc.availability_contract import digest, time_text
import test_pe7_network as fixture
spec=importlib.util.spec_from_file_location('source_eval',Path(__file__).resolve().parents[1]/'tools/pe74_source_evaluation_session_v3.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class SourceEval(unittest.TestCase):
    def test_bounded_failure_diagnostic(self):
        import json,subprocess,sys,tempfile
        compile(r.SOURCE_WRAPPER,'wrapper','exec')
        base=dict(result='SOURCE_FAILURE',stage='SUBMISSION_RECEIPT',code='SUBMISSION_NOT_CONFIRMED',
                  http_status=403,backend_error='TRUST_INVALID',source_line=12)
        self.assertEqual(r.source_failure(base),base)
        for changed in ({'stage':'private path'},{'backend_error':'secret'},{'http_status':True},{'extra':'secret'}):
            with self.assertRaises(r.Stop):r.source_failure(base|changed)
        # Run the diagnostic portion with a synthetic verified source and fake
        # HTTP transport; no socket, root privilege, or production files.
        source = '''
from pathlib import Path
from hioc.availability_contract import PolicyError
import http.client
def timed_out(*args):pass
def private_file(x):return x
def strict_json(*args,**kwargs):return {}
def assessment():return None
class MockResponse:
    status=403
    def read(self,n):return b'{"error_code":"TRUST_INVALID","sensitive":"DO_NOT_PRINT"}'
def fake_response(self):return MockResponse()
http.client.HTTPSConnection.getresponse=fake_response
def send_round():
    http.client.HTTPSConnection('127.0.0.1',18443,context=__import__('ssl').create_default_context()).getresponse().read(8193)
    raise PolicyError("SUBMISSION_NOT_CONFIRMED")
def run(config):
    assessment()
    send_round()
'''
        with tempfile.TemporaryDirectory() as d:
            config=Path(d)/'config.json';config.write_text('{}')
            code='raw='+repr(source.encode())+';path="fixture.py";config='+repr(str(config))+'\nimport json,signal,http.client'+r.SOURCE_WRAPPER.split('import json,signal,http.client',1)[1]
            out=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True)
            self.assertEqual(out.returncode,1,out.stderr)
            received=json.loads(out.stdout)
            self.assertIsInstance(received['source_line'],int)
            self.assertEqual(received,base|{'source_line':received['source_line']})
            self.assertNotIn('DO_NOT_PRINT',out.stdout)
    def test_real_constructor_and_connect_path_without_socket(self):
        import json,subprocess,sys,tempfile
        source = '''
from pathlib import Path
import http.client,socket,ssl
def timed_out(*args):pass
def private_file(x):return x
def strict_json(*args,**kwargs):return {}
def assessment():return None
def fail_connect(*args,**kwargs):raise ConnectionRefusedError("PRIVATE")
def send_round():
    conn=http.client.HTTPSConnection('127.0.0.1',18443,context=ssl.create_default_context(),timeout=5,source_address=('127.0.0.1',0))
    conn.connect()
def run(config):
    socket.create_connection=fail_connect
    assessment()
    send_round()
'''
        with tempfile.TemporaryDirectory() as d:
            config=Path(d)/'config.json';config.write_text('{}')
            code='raw='+repr(source.encode())+';path="fixture.py";config='+repr(str(config))+'\nimport json,signal,http.client'+r.SOURCE_WRAPPER.split('import json,signal,http.client',1)[1]
            out=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True)
            self.assertEqual(out.returncode,1,out.stderr)
            result=json.loads(out.stdout)
            self.assertEqual(result['stage'],'TLS_CONNECT')
            self.assertEqual(result['code'],'ConnectionRefusedError')
            self.assertIsInstance(result['source_line'],int)
            self.assertNotIn('PRIVATE',out.stdout)
    def test_real_signed_mtls_submission_with_diagnostic_wrapper(self):
        # An isolated loopback backend, synthetic identities and real signed
        # source send_round / protocol / durable store. No production assets.
        import datetime,http.client,ipaddress,json,ssl,subprocess,sys,tempfile,threading,uuid
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from hioc.availability_server import create_server,server_context
        from hioc.availability_protocol import ObservationProtocol,ObservationTrust,peer_public_key_sha256
        from hioc.availability_observation import ObservationStore
        from hioc.availability_contract import canonical
        now=datetime.datetime.now(datetime.timezone.utc)
        profile,rows,_=fixture.run()
        # Shift only fixture timestamps to current synthetic test time.
        from hioc.availability_contract import timestamp
        delta=now-timestamp(rows[0]['collected_at'])
        for row in rows:
            for field in ('observed_at','collected_at','valid_until'):
                row[field]=time_text(timestamp(row[field])+delta)
        issuer=uuid.uuid4().hex;key=b'k'*32
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def private(name,raw):
                path=root/name;path.write_bytes(raw);path.chmod(0o600);return str(path)
            ca_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'fixture CA')])
            def build(subject,public):
                return x509.CertificateBuilder().subject_name(subject).issuer_name(name).public_key(public).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1))
            ca=build(name,ca_key.public_key()).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(ca_key,hashes.SHA256())
            ca_path=private('ca',ca.public_bytes(serialization.Encoding.PEM))
            def leaf(label,server=False):
                k=rsa.generate_private_key(public_exponent=65537,key_size=2048)
                b=build(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)]),k.public_key())
                if server:b=b.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False)
                cert=b.sign(ca_key,hashes.SHA256())
                return peer_public_key_sha256(cert.public_bytes(serialization.Encoding.DER)),private(label+'.pem',cert.public_bytes(serialization.Encoding.PEM)),private(label+'.key',k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            server_pin,sc,sk=leaf('server',True)
            client_pin,cc,ck=leaf('client')
            directory=root/'state/incidents/pe7';directory.mkdir(parents=True);directory.chmod(0o700)
            store=ObservationStore(root,root/'lock')
            ids=[row['asset_id'] for row in rows]
            source=fixture.n.SOURCE
            trust=ObservationTrust(issuer,'local',key,client_pin,{i:frozenset((source,)) for i in ids},True)
            mapping=profile['source_definitions'][source]['mapping_sha256']
            with patch.multiple(local,MAPPING=mapping,TARGET=digest(ids[0]),PEER=digest(ids[1]),COHORT=frozenset(map(digest,ids))):
                protocol=ObservationProtocol(store,lambda *_:trust,lambda _:profile,lambda _:'strong',batch_validator=local.validate_batch)
                server=create_server('127.0.0.1',18443,server_context(sc,sk,ca_path),None,enabled=True,
                    allowed_ha_address='127.0.0.2',local_observation_protocol=protocol)
                server.timeout=5
                thread=threading.Thread(target=server.handle_request);thread.start()
                config=private('config.json',canonical(dict(rows=rows,profile=profile,issuer=issuer,ca=ca_path,cert=cc,key=ck,pin=server_pin)))
                raw_source = """
from pathlib import Path
import ssl,json
from hioc import availability_local_source as local
from hioc.availability_contract import digest
def timed_out(*args):pass
def private_file(x):return x
def strict_json(raw,**kwargs):return json.loads(raw)
def assessment():return None
send_round=local.send_round
def run(config):
    rows,profile=config['rows'],config['profile']
    local.MAPPING=profile['source_definitions'][local.SOURCE]['mapping_sha256']
    local.TARGET,local.PEER=[digest(x['asset_id']) for x in rows]
    local.COHORT=frozenset((local.TARGET,local.PEER))
    ctx=ssl.create_default_context(cafile=config['ca'])
    ctx.load_cert_chain(config['cert'],config['key'])
    receipt=send_round('127.0.0.1',18443,ctx,config['pin'],config['issuer'],'local',b'k'*32,rows,profile)
    print(json.dumps(receipt))
    return 0
"""
                code='raw='+repr(raw_source.encode())+';path="fixture.py";config='+repr(config)+'\nimport json,signal,http.client'+r.SOURCE_WRAPPER.split('import json,signal,http.client',1)[1]
                try:
                    out=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,timeout=10)
                    self.assertEqual(out.returncode,0,out.stdout+out.stderr)
                    self.assertEqual(json.loads(out.stdout)['observation_count'],2)
                    self.assertEqual(len(json.loads(store.path.read_bytes())['observations']),2)
                finally:
                    thread.join(6);server.server_close()
                self.assertFalse(thread.is_alive())
    def test_narrow_grants(self):
        v=dict(enabled=True,local_observation_trust={'enabled':True},issuer_trusts=[{'enabled':True}],observation_trusts=[])
        out=r.narrow_source(v)
        self.assertFalse(out['issuer_trusts'][0]['enabled'])
        self.assertTrue(out['local_observation_trust']['enabled'])
        self.assertTrue(v['issuer_trusts'][0]['enabled'])
        with self.assertRaises(r.Stop):r.narrow_source(v|{'observation_trusts':[{}]})
    def test_round_receipt_verified_against_persisted_rows(self):
        profile,rows,_=fixture.run()
        ids=[fixture.A.key,fixture.B.key]
        now=time_text(fixture.START+timedelta(seconds=20))
        value=dict(result='OBSERVATIONS_RECEIVED',round=1,completed_requests=6,receipt_sha256=digest(rows),
                   sample_ids=[x['sample_id'] for x in rows],evidence=['POSITIVE','POSITIVE'],observed_at=rows[0]['observed_at'])
        with patch.object(local,'COHORT',frozenset(map(digest,ids))),patch.object(local,'TARGET',digest(ids[0])),patch.object(local,'PEER',digest(ids[1])),patch.object(r,'now',return_value=now):
            self.assertEqual(r.round_receipt(value,1,list(reversed(rows)),ids,'POSITIVE'),rows)
            with self.assertRaises(r.Stop):r.round_receipt(value|{'receipt_sha256':'0'*64},1,rows,ids,'POSITIVE')
            with self.assertRaises(r.Stop):r.round_receipt(value,1,rows,ids,'NEGATIVE')
    def test_expected_six_state_lifecycle_and_pending_outbox(self):
        ids=[fixture.A.key,fixture.B.key];state=empty_state();incident=None
        policies=[dict(asset_id=k,store_epoch=fixture.EPOCH,revision=1,expected_availability=e,
            infrastructure_device=False,infrastructure_type=None) for k,e in zip(ids,(True,False))]
        for n,(_,kind,expected,lifecycle,outbox) in enumerate(r.PLAN):
            profile,rows,_=fixture.run(at=n*r.CADENCE,a=('NO_REPLY','NO_REPLY') if kind=='NEGATIVE' else ('REPLY','REPLY'))
            now=time_text(fixture.START+timedelta(seconds=n*r.CADENCE+20))
            for policy,row in zip(policies,rows):
                key=policy['asset_id'];case=state['cases'].get(digest(['pe7_expected_availability',key]))
                prior=state['evaluations'].get(key)
                result=evaluate(policy,'strong',profile,[row],prior['machine'] if prior else None,now,case_open=bool(case and case['lifecycle']!='resolved'))
                state=apply_evaluation(state,policy,result)
                state['evaluations'][key]=evaluation_snapshot(policy,result,profile,[row])
            def read(key):
                snap=state['evaluations'][key];e=copy.deepcopy(snap['evaluation'])
                e['freshness']='FRESH' if key==ids[0] else 'UNKNOWN'
                return dict(result='READ',policy_binding='CURRENT',current_policy_revision=1,applied_policy_revision=1,
                    expected_availability=key==ids[0],evaluation=e,observations=snap['observations'])
            incident,detail=r.check_state(state,NS(read=read),ids,expected,lifecycle,outbox,incident)
            self.assertEqual(detail['states'],[expected,'NOT_MONITORED'])
        self.assertEqual(len(state['outbox']),2)
        self.assertTrue(all(x['grant'] is None for x in state['outbox'].values()))
if __name__=='__main__':unittest.main()

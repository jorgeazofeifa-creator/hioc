"""Isolated PE-7.4 ingress fixtures; no production configuration or traffic."""
import copy
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid
from hioc import availability_local_source as local
from hioc.availability_contract import canonical, digest, PolicyError, time_text
from hioc.availability_protocol import ObservationProtocol, sign
from hioc.availability_observation import ObservationStore
import test_pe7_network as fixture


class LocalFixture(unittest.TestCase):
    def setUp(self):
        self.profile,self.rows,_=fixture.run()
        self.key=b'l'*32; self.pin='a'*64; self.issuer=uuid.uuid4().hex
        self.now=fixture.START+timedelta(seconds=19)
        self.scope=patch.multiple(local,MAPPING=self.profile['source_definitions'][fixture.n.SOURCE]['mapping_sha256'],
            TARGET=digest(fixture.A.key),PEER=digest(fixture.B.key),COHORT=frozenset((digest(fixture.A.key),digest(fixture.B.key))))
        self.scope.start();self.addCleanup(self.scope.stop)
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.root=Path(self.directory.name);self.root.chmod(0o700)
        self.entry=dict(issuer=self.issuer,key_id='local',assertion_key_file=self.secret('local',self.key),
                        client_spki_sha256=self.pin,sources={r['asset_id']:[fixture.n.SOURCE] for r in self.rows},enabled=True)
        self.remote=dict(issuer=uuid.uuid4().hex,key_id='operator',assertion_key_file=self.secret('operator',b'o'*32),
                         client_spki_sha256='b'*64)
        self.configuration=dict(local_observation_trust=self.entry,issuer_trusts=[self.remote],observation_trusts=[])
        self.profiles=lambda _: self.profile
    def secret(self,name,secret):
        path=self.root/name;path.write_bytes(secret);path.chmod(0o600);return str(path)
    def trust(self):return local.local_trust(self.configuration,self.issuer,'local',self.profiles)
    def envelope(self,rows):
        payload=dict(observations=rows)
        return canonical(sign(dict(issuer=self.issuer,key_id='local',audience='hioc.pe7.observation',
            request_id=uuid.uuid4().hex,issued_at=time_text(self.now),expires_at=time_text(self.now+timedelta(seconds=10)),
            method='POST',path=local.ROUTE,payload_sha256=digest(payload)),payload,self.key))
    def test_exact_scope_trust_and_profile(self):
        self.assertEqual(set(self.trust().sources),{fixture.A.key,fixture.B.key})
        self.profile['grace_seconds']=121
        with self.assertRaises(PolicyError):self.trust()
    def test_revocation_and_shared_identity_fail(self):
        self.entry['enabled']=False
        with self.assertRaises(PolicyError):self.trust()
        self.entry['enabled']=True
        for field,value in [('issuer',self.issuer),('client_spki_sha256',self.pin),('assertion_key_file',self.entry['assertion_key_file'])]:
            with patch.dict(self.remote,{field:value}):
                with self.assertRaises(PolicyError):self.trust()
    def test_exact_complete_batch_and_peer_control(self):
        local.validate_batch(self.rows)
        _,negative,_=fixture.run(a=('NO_REPLY','NO_REPLY'))
        local.validate_batch(negative)
        _,peer_negative,_=fixture.run(b=('NO_REPLY','NO_REPLY'))
        for rows in (self.rows[:1],peer_negative,[self.rows[0],negative[1]]):
            with self.assertRaises(PolicyError):local.validate_batch(rows)
        invalid=copy.deepcopy(negative);invalid[1]['evidence_kind']='UNKNOWN'
        with self.assertRaises(PolicyError):local.validate_batch(invalid)
    def test_authenticated_protocol_actual_store_replay_and_denials(self):
        directory=self.root/'state/incidents/pe7';directory.mkdir(parents=True);directory.chmod(0o700)
        store=ObservationStore(self.root,self.root/'lock')
        proto=ObservationProtocol(store,lambda *_:self.trust(),self.profiles,lambda _:'strong',lambda:self.now,
                                   batch_validator=local.validate_batch)
        request=self.envelope(self.rows)
        self.assertEqual(proto.handle(local.ROUTE,request,'b'*64)['result'],'error')
        self.assertEqual(proto.handle(local.ROUTE,self.envelope(self.rows[:1]),self.pin)['result'],'error')
        self.assertFalse(store.path.exists())
        self.assertEqual(proto.handle(local.ROUTE,request,self.pin)['observation_count'],2)
        original=store.path.read_bytes()
        self.assertEqual(proto.handle(local.ROUTE,request,self.pin)['error_code'],'REPLAY_CONFLICT')
        self.entry['enabled']=False
        self.assertEqual(proto.handle(local.ROUTE,self.envelope(self.rows),self.pin)['result'],'error')
        self.assertEqual(store.path.read_bytes(),original)

    def test_client_requires_pinned_mtls_and_exact_receipt_no_retry(self):
        import ssl
        context=ssl.create_default_context()
        # Platform defaults differ (including the native PI3 OpenSSL build).
        # Match the actual source CLI's explicit minimum; do not relax the gate.
        context.minimum_version=ssl.TLSVersion.TLSv1_2
        connection=Mock();connection.getresponse.return_value.status=200
        connection.getresponse.return_value.read.return_value=canonical(dict(schema_version='1.0',result='observations_received',observation_count=2))
        args=('127.0.0.1',18443,context,'c'*64,self.issuer,'local',self.key,self.rows,self.profile)
        with patch.object(local.http.client,'HTTPSConnection',return_value=connection) as transport,patch.object(local,'peer_public_key_sha256',return_value='c'*64):
            context.minimum_version=ssl.TLSVersion.MINIMUM_SUPPORTED
            with self.assertRaisesRegex(PolicyError,'TRUST_INVALID'):
                local.send_round(*args,clock=lambda:self.now)
            transport.assert_not_called()
            context.minimum_version=ssl.TLSVersion.TLSv1_2
            receipt=local.send_round(*args,clock=lambda:self.now)
            self.assertEqual(receipt['observation_count'],2)
            transport.assert_called_once_with('127.0.0.1',18443,context=context,timeout=5,source_address=('127.0.0.1',0))
            raw=connection.request.call_args.args[2]
            sink=Mock();proto=ObservationProtocol(sink,lambda *_:self.trust(),self.profiles,lambda _:'strong',lambda:self.now,batch_validator=local.validate_batch)
            self.assertEqual(proto.handle(local.ROUTE,raw,self.pin)['result'],'observations_received')
            connection.getresponse.return_value.read.return_value=b'{}'
            with self.assertRaises(PolicyError):local.send_round(*args,clock=lambda:self.now)
            self.assertEqual(connection.request.call_count,2)
            self.assertEqual(connection.close.call_count,2)
        with patch.object(local.http.client,'HTTPSConnection',return_value=connection),patch.object(local,'peer_public_key_sha256',return_value='d'*64):
            with self.assertRaises(PolicyError):local.send_round(*args,clock=lambda:self.now)
            self.assertEqual(connection.request.call_count,2)

    def test_real_mtls_local_route_and_remote_separation(self):
        import datetime,http.client,ipaddress,socket,ssl,threading
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.primitives import hashes,serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from hioc.availability_server import create_server,server_context
        from hioc.availability_protocol import peer_public_key_sha256
        now=datetime.datetime.now(datetime.timezone.utc)
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'PE74 synthetic CA')])
        def builder(subject,public):
            return x509.CertificateBuilder().subject_name(subject).issuer_name(name).public_key(public).serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1))
        ca=builder(name,key.public_key()).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(key,hashes.SHA256())
        ca_path=self.secret('ca',ca.public_bytes(serialization.Encoding.PEM))
        def leaf(label,server=False):
            private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
            b=builder(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)]),private.public_key())
            if server:b=b.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False)
            cert=b.sign(key,hashes.SHA256())
            return cert,self.secret(label+'.pem',cert.public_bytes(serialization.Encoding.PEM)),self.secret(label+'.key',private.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        _,sc,sk=leaf('server',True);client,cc,ck=leaf('client');self.pin=peer_public_key_sha256(client.public_bytes(serialization.Encoding.DER));self.entry['client_spki_sha256']=self.pin
        sink=Mock();proto=ObservationProtocol(sink,lambda *_:self.trust(),self.profiles,lambda _:'strong',lambda:self.now,batch_validator=local.validate_batch)
        operator=Mock();operator.handle.return_value={'fixture':'operator'}
        ha=Mock();ha.handle.return_value={'fixture':'HA observation route'}
        with socket.socket() as holder:holder.bind(('127.0.0.1',0));port=holder.getsockname()[1]
        server=create_server('127.0.0.1',port,server_context(sc,sk,ca_path),operator,enabled=True,
                             allowed_ha_address='127.0.0.2',observation_protocol=ha,local_observation_protocol=proto)
        server.timeout=2
        ctx=ssl.create_default_context(cafile=ca_path);ctx.load_cert_chain(cc,ck)
        def request(address,path,raw):
            thread=threading.Thread(target=server.handle_request);thread.start()
            conn=http.client.HTTPSConnection('127.0.0.1',port,context=ctx,timeout=2,source_address=(address,0))
            try:
                conn.request('POST',path,raw,{'Content-Type':'application/json'});r=conn.getresponse();r.read();return r.status
            finally:conn.close();thread.join(3);self.assertFalse(thread.is_alive())
        try:
            self.assertEqual(request('127.0.0.1','/pe7/v1/policy/get',b'{}'),403)
            operator.handle.assert_not_called()
            self.assertEqual(request('127.0.0.1',local.ROUTE,self.envelope(self.rows)),200)
            sink.commit.assert_called_once_with(self.rows);ha.handle.assert_not_called()
            self.assertEqual(request('127.0.0.2',local.ROUTE,b'{}'),200)
            ha.handle.assert_called_once();sink.commit.assert_called_once()
            self.assertEqual(request('127.0.0.2','/pe7/v1/policy/get',b'{}'),200)
            operator.handle.assert_called_once()
        finally:server.server_close()

if __name__=='__main__':unittest.main()

"""Isolated credential and disabled config invariants (no native production I/O)."""
import datetime as dt
import importlib.util
from pathlib import Path
import unittest
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID,NameOID

spec=importlib.util.spec_from_file_location('trust',Path(__file__).resolve().parents[1]/'tools/pe74_source_trust.py')
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)


class Crypto:
    @staticmethod
    def crypto():return x509,hashes,serialization,ec,ExtendedKeyUsageOID,NameOID


class Files:
    parent='/tmp/private-source'


class TestTrust(unittest.TestCase):
    def setUp(self):
        self.q=Crypto()
        self.plan=dict(ca_name='HIOC Offline Root CA',valid_days=365)
        self.now=dt.datetime.now(dt.timezone.utc)
        self.key=ec.generate_private_key(ec.SECP256R1())
        subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,self.plan['ca_name'])])
        self.ca=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(self.key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(self.now-dt.timedelta(days=1))
            .not_valid_after(self.now+dt.timedelta(days=90))
            .add_extension(x509.BasicConstraints(ca=True,path_length=0),True)
            .add_extension(x509.KeyUsage(False,False,False,False,False,True,True,False,False),True)
            .sign(self.key,hashes.SHA256())).public_bytes(serialization.Encoding.PEM)
        self.password=b'isolated_fixture_password'
        self.encrypted=self.key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(self.password))
        self.private,self.csr=t.request(self.q)

    def issue(self,csr=None):
        return t.issue(self.q,self.plan,self.ca,self.encrypted,self.password,csr or self.csr,self.now)

    def validate(self,chain,private=None):
        return t.validate_chain(self.q,self.plan,chain,self.ca,self.csr,private or self.private,self.now)

    def test_client_auth_only_and_expiry_cap(self):
        chain=self.issue()
        leaf=x509.load_pem_x509_certificates(chain)[0]
        self.assertEqual(self.validate(chain),t.spki(self.q,leaf))
        self.assertEqual(leaf.not_valid_after_utc,x509.load_pem_x509_certificate(self.ca).not_valid_after_utc)
        self.assertEqual(list(leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value),[ExtendedKeyUsageOID.CLIENT_AUTH])
        with self.assertRaises(t.Stop):self.validate(chain,t.request(self.q)[0])

    def test_wrong_ca_password_and_request_rejected(self):
        with self.assertRaises(ValueError):
            t.issue(self.q,self.plan,self.ca,self.encrypted,b'wrong',self.csr,self.now)
        csr=(x509.CertificateSigningRequestBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Other')]))
            .sign(self.key,hashes.SHA256()).public_bytes(serialization.Encoding.PEM))
        with self.assertRaises(t.Stop):self.issue(csr)
        csr=(x509.CertificateSigningRequestBuilder().subject_name(t.name(x509,NameOID))
            .add_extension(x509.BasicConstraints(ca=True,path_length=0),True)
            .sign(self.key,hashes.SHA256()).public_bytes(serialization.Encoding.PEM))
        with self.assertRaises(t.Stop):self.issue(csr)

    def test_plan_and_csr_hashes_bind_request(self):
        one=t.public_request(self.plan,self.ca,self.csr)
        self.assertNotEqual(one,t.public_request(self.plan,self.ca,t.request(self.q)[1]))
        self.assertNotEqual(one,t.public_request(dict(self.plan,valid_days=1),self.ca,self.csr))
        self.assertEqual(one['mapping_sha256'],t.MAPPING)

    def test_configuration_disabled_and_operator_unchanged(self):
        operator=dict(enabled=False,issuer='operator',actors={'owner':{'get':['original']}})
        original=dict(enabled=False,issuer_trusts=[operator],client_ca='/old/ca')
        a,b=t.material_config(self.q,Files(),original,{'target':{},'peer':{}},'local','client_pin','server_pin')
        self.assertEqual(a['issuer_trusts'],original['issuer_trusts'])
        self.assertNotIn('local_observation_trust',original)
        self.assertFalse(a['enabled']);self.assertFalse(b['enabled'])
        self.assertFalse(a['local_observation_trust']['enabled'])
        self.assertEqual(a['observation_trusts'],[])
        self.assertEqual(a['local_observation_trust']['sources'],{'target':[t.SOURCE_ID],'peer':[t.SOURCE_ID]})
        self.assertEqual(b['ca_file'],'/old/ca')
        self.assertNotEqual(b['client_key'],'/old/client.key')


if __name__=='__main__':unittest.main()

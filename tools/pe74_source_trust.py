#!/usr/bin/env python3
"""One bounded disabled source identity, under existing PE-7.3 CA custody.

The production adapter, HA, Asset store, evaluator and scheduler are untouched.
Only public CSR/issuance data crosses UID1000/root. No recurring execution,
automatic retry, CA regeneration or existing trust overwrite.
"""
import argparse
import base64
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys
import types
import uuid

USER = Path('/home/jazofv1')
HOME = USER/'hioc'
SOURCE = USER/'hioc-release-source'
PRIVATE = HOME/'hioc_pe74_targeted_v1'
TOOLKIT = '.hioc-pe73-completion-96cdbf4f64328b9f'
MANIFEST = '96cdbf4f64328b9f48bc0f9a53d9fda321fe7c526424b86b406f2a0fdeea5da5'
COMPLETION_SHA = '12900d8cdfb32f4a699aba4d6abce511cf4e1cdfd294d42d95a5f1f78100d070'
DELIVERY = '1e35820f3e6875c081ad16444ba52cb1867d9a82'
DELIVERY_SHA = '2c22ddfbb2d2d75223fe0e8151b62664cddc849d71cac40b62c930596ed52178'
JOURNAL = 'b0547f4f537f7119247fd531c9c108d8cf1ff4bc22b84e202ac7e248aae1f3b4'
MAPPING = '2cb41980d20af5ba33daf9104d8b31bf4f418e34ec9b525a7886844ad99a411e'
SOURCE_ID = 'pi3_targeted_network_v1'
CN = 'HIOC PI3 Targeted Network Source'
ADDRESS = '192.168.100.252'
TARGETS = ('192.168.100.115','192.168.100.247')
KEY_ID = 'pi3_targeted_network_v1'
RECEIPT = 'pe74-targeted-client-issuance.json'
AUTH = 'PE74_DISABLED_TARGETED_TRUST_APPROVED'
LIMIT = 1048576


class Stop(ValueError): pass


def need(ok, code):
    if not ok: raise Stop(code)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def canonical(value): return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def name(x, oid): return x.Name([x.NameAttribute(oid.COMMON_NAME,CN)])


def checked_module(path, expected):
    raw=path.read_bytes()
    need(len(raw)<=LIMIT and sha(raw)==expected,'TOOLKIT_IDENTITY')
    value=types.ModuleType(path.stem+'_pe74');value.__file__=str(path)
    exec(compile(raw,str(path),'exec'),value.__dict__)
    return value


def completion(root):
    path=root/TOOLKIT/'tools'/'pe73_completion.py'
    # Root never loads user-owned code or a user-controlled environment.
    if root==Path('/root'):
        for p in (path,*path.parents):
            i=p.lstat()
            need(i.st_uid==0 and not stat.S_IMODE(i.st_mode)&0o022 and not stat.S_ISLNK(i.st_mode),'ROOT_TOOLKIT_ANCESTRY')
    c=checked_module(path,COMPLETION_SHA)
    c.toolkit(MANIFEST)
    return c


def read(files,filename): return files.read(files.parent+'/'+filename)


def write(files,filename,raw): files.provision(files.parent+'/'+filename,raw)


def absent(files,filename):
    try: read(files,filename)
    except FileNotFoundError: return
    raise Stop('EXISTING_MATERIAL_NO_RETRY')


def request(q):
    x,h,s,ec,_,oid=q.crypto()
    key=ec.generate_private_key(ec.SECP256R1())
    csr=x.CertificateSigningRequestBuilder().subject_name(name(x,oid)).sign(key,h.SHA256())
    return key.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.NoEncryption()),csr.public_bytes(s.Encoding.PEM)


def validate_request(q,raw):
    x,h,_,ec,_,oid=q.crypto()
    need(type(raw) is bytes and 0<len(raw)<=16384,'CSR_SIZE')
    csr=x.load_pem_x509_csr(raw);public=csr.public_key()
    need(csr.is_signature_valid and csr.subject==name(x,oid) and len(csr.extensions)==0 and
        isinstance(public,ec.EllipticCurvePublicKey) and public.curve.name=='secp256r1' and
        isinstance(csr.signature_hash_algorithm,h.SHA256),'CSR_SCOPE')
    return csr


def ca_certificate(q,raw,plan,now):
    x,_,_,_,_,oid=q.crypto();ca=x.load_pem_x509_certificate(raw)
    need(ca.subject==x.Name([x.NameAttribute(oid.COMMON_NAME,plan['ca_name'])]) and
        ca.not_valid_before_utc<=now<ca.not_valid_after_utc and
        ca.extensions.get_extension_for_class(x.BasicConstraints).value.ca and
        ca.extensions.get_extension_for_class(x.KeyUsage).value.key_cert_sign,'CA_IDENTITY_OR_EXPIRY')
    ca.verify_directly_issued_by(ca)
    return ca


def issue(q,plan,ca_raw,encrypted,password,csr_raw,now):
    import ipaddress
    x,h,s,ec,eku,_=q.crypto();csr=validate_request(q,csr_raw)
    ca=ca_certificate(q,ca_raw,plan,now);key=s.load_pem_private_key(encrypted,password=password)
    need(isinstance(key,ec.EllipticCurvePrivateKey) and key.public_key().public_numbers()==ca.public_key().public_numbers(),'CA_KEY_MISMATCH')
    public=csr.public_key()
    cert=(x.CertificateBuilder().subject_name(csr.subject).issuer_name(ca.subject).public_key(public)
        .serial_number(x.random_serial_number()).not_valid_before(now-dt.timedelta(minutes=1))
        .not_valid_after(min(now+dt.timedelta(days=min(365,plan['valid_days'])),ca.not_valid_after_utc))
        .add_extension(x.BasicConstraints(ca=False,path_length=None),True)
        .add_extension(x.KeyUsage(True,False,False,False,False,False,False,False,False),True)
        .add_extension(x.SubjectKeyIdentifier.from_public_key(public),False)
        .add_extension(x.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()),False)
        .add_extension(x.SubjectAlternativeName([x.IPAddress(ipaddress.ip_address(ADDRESS))]),False)
        .add_extension(x.ExtendedKeyUsage([eku.CLIENT_AUTH]),False).sign(key,h.SHA256()))
    cert.verify_directly_issued_by(ca)
    return cert.public_bytes(s.Encoding.PEM)+ca_raw


def spki(q,cert):
    _,_,s,_,_,_=q.crypto()
    return sha(cert.public_key().public_bytes(s.Encoding.DER,s.PublicFormat.SubjectPublicKeyInfo))


def validate_chain(q,plan,raw,ca_raw,csr_raw,key_raw,now):
    import ipaddress
    x,_,s,_,eku,_=q.crypto()
    need(type(raw) is bytes and len(raw)<=32768,'CERTIFICATE_SIZE')
    certs=x.load_pem_x509_certificates(raw);ca=ca_certificate(q,ca_raw,plan,now)
    need(len(certs)==2 and certs[1]==ca,'CERTIFICATE_CHAIN')
    cert=certs[0];cert.verify_directly_issued_by(ca)
    csr=validate_request(q,csr_raw);key=s.load_pem_private_key(key_raw,password=None)
    need(cert.public_key().public_numbers()==csr.public_key().public_numbers()==key.public_key().public_numbers() and
        cert.subject==csr.subject and cert.not_valid_before_utc<=now<cert.not_valid_after_utc<=min(now+dt.timedelta(days=min(365,plan['valid_days'])),ca.not_valid_after_utc) and
        not cert.extensions.get_extension_for_class(x.BasicConstraints).value.ca and
        list(cert.extensions.get_extension_for_class(x.ExtendedKeyUsage).value)==[eku.CLIENT_AUTH] and
        list(cert.extensions.get_extension_for_class(x.SubjectAlternativeName).value)==[x.IPAddress(ipaddress.ip_address(ADDRESS))] and
        cert.extensions.get_extension_for_class(x.KeyUsage).value.digital_signature,'CERTIFICATE_SCOPE')
    return spki(q,cert)


def public_request(plan,ca_raw,csr_raw):
    return dict(schema=1,role='pi3_targeted_network',plan_sha256=sha(canonical(plan)),ca_sha256=sha(ca_raw),csr_sha256=sha(csr_raw),mapping_sha256=MAPPING)


def load_request(files,plan,ca_raw):
    raw=read(files,'source.csr');intent=public_request(plan,ca_raw,raw)
    need(read(files,'request.json')==canonical(intent),'PUBLIC_REQUEST_BINDING')
    return raw,intent


def verify_delivery():
    # Import only the independently verified prior candidate, not current branch code.
    import subprocess
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',DELIVERY+':tools/pe74_source_delivery.py'],cwd=SOURCE,timeout=20)
    need(sha(raw)==DELIVERY_SHA,'DELIVERY_RUNNER_IDENTITY')
    d=types.ModuleType('pe74_delivery');d.__file__=str(SOURCE/'tools/pe74_source_delivery.py')
    exec(compile(raw,d.__file__,'exec'),d.__dict__)
    primitive,payload=d.source_gate()
    controller=d.Delivery(primitive.NativeFS(HOME),payload)
    report=controller.verify()
    need(report['journal_sha256']==JOURNAL,'DELIVERY_RECEIPT_DRIFT')
    return d,controller


def runtime_context():
    c=completion(USER);q,binding=c.environment('pi3')
    files,plan,_,_=c.private(q,binding,'pi3')
    packet=json.loads(read(files,'packet.json'))
    backend=packet['backend']
    need(backend==q.packet(plan,binding.spki(binding.certificates(read(files,'client-chain.pem'))[0]),binding)['backend'] and
         backend['enabled'] is False and len(backend['issuer_trusts'])==1 and
         backend['bind_address']==ADDRESS and backend['port']==18443 and plan['valid_days']==365,'ACCEPTED_BACKEND_PACKET_DRIFT')
    with binding.TrustSide('backend',files,binding.native_packet(files,files.parent+'/packet.json')).context(): pass
    ca=read(files,'ca.pem');ca_certificate(q,ca,plan,dt.datetime.now(dt.timezone.utc))
    return q,binding,files,plan,backend,ca


def profile_assessment():
    sys.path.insert(0,str(HOME/'pi4/lib'))
    from hioc.availability_network import read_snapshot
    from hioc.availability_local_source import validate_scope
    from hioc.availability_contract import digest
    snap=read_snapshot(str(HOME/'state/inventory/inventory.json'),'/etc/pihole/dhcp.leases',TARGETS,'eth0','192.168.100.1')
    profile=snap.profile()
    ids=[b.key for b in snap.targets]
    validate_scope(ids,profile)
    need(snap.local_ip==ADDRESS,'LOCAL_ADDRESS_DRIFT')
    return dict(zip(ids,[profile,profile]))


def material_config(q,files,backend,profiles,issuer,pin,server_pin):
    # Preserve the historical operator policy and its identity unchanged/disabled.
    # A later, separately authorized finite activation gets an exact cohort ACL.
    local=dict(enabled=False,issuer=issuer,key_id=KEY_ID,assertion_key_file=files.parent+'/assertion.key',
        client_spki_sha256=pin,sources={key:[SOURCE_ID] for key in profiles})
    candidate=dict(backend,enabled=False,observation_trusts=[],profile_file=files.parent+'/profiles.json',local_observation_trust=local)
    source=dict(enabled=False,inventory=str(HOME/'state/inventory/inventory.json'),leases='/etc/pihole/dhcp.leases',
        interface='eth0',gateway='192.168.100.1',target=TARGETS[0],peer=TARGETS[1],server_address=ADDRESS,server_pin=server_pin,
        ca_file=backend['client_ca'],client_certificate=files.parent+'/source-chain.pem',client_key=files.parent+'/source.key',
        assertion_key_file=local['assertion_key_file'],issuer=issuer,key_id=KEY_ID)
    return candidate,source


def root_context():
    c=completion(Path('/root'));q,binding=c.environment('ca')
    custody=c.module('pe73_ca_custody')
    index=binding.PrivateFiles(str(USER/TOOLKIT/'session'),(1000,1000))
    ctx=json.loads(read(index,'context.json'))
    need(re.fullmatch('/home/jazofv1/hioc/hioc_pe73_[0-9a-f]{16}',ctx['parent']) is not None,'PUBLIC_PLAN_PARENT')
    old=binding.PrivateFiles(ctx['parent'],(1000,1000));plan=q.read_plan(old)
    need(sha(canonical(plan))==ctx['plan_sha256'] and plan['valid_days']==365 and
        plan['backend_address']==ADDRESS,'PUBLIC_PLAN_DRIFT')
    vault=custody.vault_files(q)
    need(read(vault,'plan.sha256')==sha(canonical(plan)).encode(),'CA_PLAN_DRIFT')
    absent(vault,RECEIPT)
    ca=read(vault,'ca.pem');need(ca==read(old,'ca.pem'),'CA_EXPORT_DRIFT')
    ca_certificate(q,ca,plan,dt.datetime.now(dt.timezone.utc))
    # Existing public issuance files must already exist. No changes to them.
    for role in ('server','client'):
        old_receipt=json.loads(read(vault,role+'-issuance.json'))
        need(old_receipt['role']==role and old_receipt['plan_sha256']==sha(canonical(plan)),'PRIOR_CA_ISSUANCE_DRIFT')
    return q,binding,vault,plan,ca


def do_root_sign():
    q,binding,vault,plan,ca=root_context()
    files=binding.PrivateFiles(str(PRIVATE),(1000,1000))
    csr,intent=load_request(files,plan,ca);validate_request(q,csr)
    password=q.private_input('Existing offline CA passphrase (not stored or echoed): ').encode()
    chain=issue(q,plan,ca,read(vault,'ca-offline.key'),password,csr,dt.datetime.now(dt.timezone.utc))
    response=dict(intent,chain=base64.b64encode(chain).decode())
    write(vault,RECEIPT,canonical(response))
    return response


def user_action(action,public_response):
    d,delivery=verify_delivery()
    q,binding,old,plan,backend,ca=runtime_context()
    profiles=profile_assessment()
    files=binding.PrivateFiles(str(PRIVATE),(1000,1000))
    if action=='assess':
        need(not os.path.lexists(PRIVATE),'EXISTING_MATERIAL_NO_RETRY')
        return dict(result='READY_DISABLED_TARGETED_TRUST',profile_count=2,mapping_sha256=MAPPING,production_activation=False,
            setpriv_available=Path('/usr/bin/setpriv').is_file(),lease_readable=True)
    with d.common_mutex(delivery.fs):
        delivery.verify()
        if action=='prepare':
            need(not os.path.lexists(PRIVATE),'EXISTING_MATERIAL_NO_RETRY')
            key,csr=request(q);intent=public_request(plan,ca,csr)
            os.mkdir(PRIVATE,0o700)
            with files.directory() as fd: os.fsync(fd)
            with delivery.fs.directory() as fd: os.fsync(fd)
            secret=os.urandom(32)
            need(secret!=read(old,'assertion.key'),'ASSERTION_COLLISION')
            issuer=uuid.uuid4().hex;need(issuer!=plan['issuer'],'ISSUER_COLLISION')
            for filename,raw in (('source.key',key),('source.csr',csr),('assertion.key',secret),
                ('identity.json',canonical({'issuer':issuer,'key_id':KEY_ID})),('profiles.json',canonical(profiles)),('request.json',canonical(intent))):
                write(files,filename,raw)
            return dict(result='SOURCE_REQUEST_PREPARED_DISABLED',request_sha256=sha(canonical(intent)),production_activation=False)
        csr,intent=load_request(files,plan,ca)
        need(read(files,'profiles.json')==canonical(profiles),'PROFILE_DRIFT')
        identity=json.loads(read(files,'identity.json'))
        need(set(identity)=={'issuer','key_id'} and uuid.UUID(hex=identity['issuer']).version==4 and
            uuid.UUID(hex=identity['issuer']).hex==identity['issuer'] and identity['issuer']!=plan['issuer'] and identity['key_id']==KEY_ID,'SOURCE_IDENTITY')
        secret=read(files,'assertion.key')
        need(len(secret)==32 and secret!=read(old,'assertion.key'),'SOURCE_ASSERTION')
        if action=='finalize':
            for filename in ('source-chain.pem','backend.disabled.json','source.disabled.json'):
                absent(files,filename)
            need(type(public_response) is str and len(public_response)<=65536,'PUBLIC_RESPONSE_SIZE')
            value=json.loads(public_response)
            need(type(value) is dict and set(value)==set(intent)|{'chain'} and {k:value[k] for k in intent}==intent,'PUBLIC_RESPONSE_SCOPE')
            chain=base64.b64decode(value['chain'],validate=True)
        else:
            chain=read(files,'source-chain.pem')
        pin=validate_chain(q,plan,chain,ca,csr,read(files,'source.key'),dt.datetime.now(dt.timezone.utc))
        need(pin!=backend['issuer_trusts'][0]['client_spki_sha256'],'SOURCE_CERTIFICATE_COLLISION')
        server_pin=binding.spki(binding.certificates(read(old,'server-chain.pem'))[0])
        candidate,source=material_config(q,files,backend,profiles,identity['issuer'],pin,server_pin)
        if action=='finalize':
            write(files,'source-chain.pem',chain)
            write(files,'backend.disabled.json',canonical(candidate))
            write(files,'source.disabled.json',canonical(source))
        need(read(files,'backend.disabled.json')==canonical(candidate) and read(files,'source.disabled.json')==canonical(source),'DISABLED_CONFIGURATION_DRIFT')
        delivery.verify()
        return dict(result='TARGETED_TRUST_PREPARED_DISABLED',mapping_sha256=MAPPING,profile_count=2,
            public_certificate_sha256=sha(chain),backend_configuration_sha256=sha(canonical(candidate)),source_configuration_sha256=sha(canonical(source)),
            ca_reused=True,operator_trust_preserved=True,ha_observation_trust=False,production_activation=False,recurring_activation=False,asset_migration=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('assess','assess-ca','prepare','sign','finalize','verify'))
    parser.add_argument('--authorization');parser.add_argument('--public-response')
    args=parser.parse_args()
    try:
        need(args.action in ('assess','assess-ca','verify') or args.authorization==AUTH,'AUTHORIZATION_REQUIRED')
        need((args.action=='finalize')==(args.public_response is not None),'PUBLIC_RESPONSE_PARAMETER')
        if args.action=='assess-ca':
            root_context();result=dict(result='READY_EXISTING_CA_CUSTODY',production_activation=False)
        else:result=do_root_sign() if args.action=='sign' else user_action(args.action,args.public_response)
        print(canonical(result).decode(),flush=True)
        return 0
    except (Exception,KeyboardInterrupt) as error:
        code=str(error)
        if not re.fullmatch('[A-Z][A-Z0-9_]{0,127}',code):code=type(error).__name__
        print(canonical(dict(result='STOP_NO_AUTOMATIC_RETRY',error=code,action=args.action,production_activation=False,
            retained_state='REVIEW_PRIVATE_PREPARATION_IF_PRESENT')).decode(),file=sys.stderr,flush=True)
        return 1


if __name__=='__main__':raise SystemExit(main())

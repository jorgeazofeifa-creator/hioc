#!/usr/bin/env python3
"""Guarded PE-7.4 disabled seven-file delivery, using accepted PE-7.3 NativeFS.

No activation, credentials, configuration, Asset migration, evaluation, or
scheduler edits. Source-only by default; exact operator authority for mutation.
No automatic retry or rollback. A retained pending journal is uncertainty.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import stat
import subprocess
import sys
import types

SOURCE = Path('/home/jazofv1/hioc-release-source')
HOME = Path('/home/jazofv1/hioc')
BASE = 'eb53456f0a2b7f57436e9f820d04b767cffda032'
PAYLOAD = '57b4819c0982f3e7508e0f48cc94e584120d73f5'
TX = 'backups/pe74-source-delivery-v1'
PRIMITIVES = 'tools/hioc-pe73-pi3-delivery.py'
PRIMITIVES_SHA = '76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2'
BASELINE = [
  {
    "path": "pi4/bin/hioc-assets.py",
    "sha256": "43d84f837243606ee58fb64f3febbc28f7766d05378045b42213c7adf48127ab",
    "mode": 448
  },
  {
    "path": "pi4/bin/hioc-availability-adapter.py",
    "sha256": "60a6437c34b56c423b3513b83bfa1e50d31334e43b995a6ca4dbfff0c68b0852",
    "mode": 448
  },
  {
    "path": "pi4/bin/hioc-incident-engine-v2.py",
    "sha256": "6e9ec9d591ae2e48d19825c095aceb54542405329c842e271a367094475ffffe",
    "mode": 493
  },
  {
    "path": "pi4/lib/hioc/asset_policy.py",
    "sha256": "87bc525e8a87db2c7c749536be9c190e7fb92197b2f12eb89757332c552dc26f",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/assets.py",
    "sha256": "5a06d401c7496871c878337a32ec85a37dae53ba7e74fe97e30446f4d720f3ac",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/availability.py",
    "sha256": "8b10bf0ced9e280a0d634fe4ec0082d6f267c1a5fd8c8abcae34e5660b2ba54d",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/availability_contract.py",
    "sha256": "b27f422e6badd13aefff5f75c1dfd03859f60b927be02721c95e56f18b4eaef3",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/availability_incidents.py",
    "sha256": "f3d700b10b1de607dd32a36603bd6399a956450fa0a0eb75def4491567a39f5f",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/availability_observation.py",
    "sha256": "16722847de9d0a44097d82fffa1056a94efefb9b3eeac3e955336574db324ac0",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/availability_protocol.py",
    "sha256": "1a6ab763a0aefc9eca5a0a748a60a4b0d874c50611322bc15dd757cd55153608",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/availability_server.py",
    "sha256": "406cb71e787eafee6c1c780f70167449a9196eacdfe8222fa1cce66312952ab2",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/classification.py",
    "sha256": "003ccb0eaead3476b85b8e2458d39199a84b439006f165f3fec8341c41a6eaa1",
    "mode": 384
  },
  {
    "path": "pi4/lib/hioc/mqtt.py",
    "sha256": "126cfcc6c6780be79e8ed6c1ce7b27f4088edfde7221794ced62bf31e24095d4",
    "mode": 420
  }
]
DELTA = [
  {
    "path": "pi4/lib/hioc/availability_network.py",
    "git_blob": "c2aad1a51ae5204221aeecb2f184389214e7d27b",
    "sha256": "807dc3e42cca729a1c189d70e5eaf449ea04ec5ced8cb412ef54f3ff35666cbd",
    "mode": 384,
    "replace": False
  },
  {
    "path": "pi4/lib/hioc/availability_observation.py",
    "git_blob": "828e604c6880262e708fd2ba610f4a74d9f436ae",
    "sha256": "8dacc940eacbfef532b6d9b5b9eb77a327d6e87f2280882fc7104a50bc427fd8",
    "mode": 384,
    "replace": True
  },
  {
    "path": "pi4/lib/hioc/availability_protocol.py",
    "git_blob": "ffebdc1be1883d5bbfd26676df82b9aefd763705",
    "sha256": "f6acf4db0c31d802259690ff93e55fd9e3da66b4721abd985e4b6f6edca4ea75",
    "mode": 384,
    "replace": True
  },
  {
    "path": "pi4/lib/hioc/availability_server.py",
    "git_blob": "b1ad35fa4758da152439c03f5abaad6d966e75b2",
    "sha256": "fc6eec0d767978d5d4c11b66763f21ee081ef4c6a51df0c4ccd2e05a1d44bd08",
    "mode": 384,
    "replace": True
  },
  {
    "path": "pi4/lib/hioc/availability_local_source.py",
    "git_blob": "da7a1e58634df505e5045891a3f662324d9dfbbc",
    "sha256": "850455e77ae26725b8a9d3eca65152f0791b780930f83ed3a0dc72f2d6b8a819",
    "mode": 384,
    "replace": False
  },
  {
    "path": "pi4/bin/hioc-submit-targeted-network.py",
    "git_blob": "23196d60b8843a786a7c45ee7a16ee9a8a4f06bd",
    "sha256": "941a8804cd62249eb1f2bd3c6df44a28c7f7a9d4c63eb151ec3aad9fe707f1cd",
    "mode": 448,
    "replace": False
  },
  {
    "path": "pi4/bin/hioc-availability-adapter.py",
    "git_blob": "11d015933f7342f5eba6812b57bcccf4fc4563f8",
    "sha256": "5407d9ac9f4e207c81cbd3818839a4e23f9f33a5ba59e97c6da30e00cdf7f832",
    "mode": 448,
    "replace": True
  }
]
DEPENDENCIES = [
  {
    "path": "pi4/lib/hioc/home_assistant_association.py",
    "sha256": "9a9be5812f3481146de7546875320eb6adec65ca5a2b3230ff5fec378892c7c1"
  },
  {
    "path": "pi4/lib/hioc/service_association.py",
    "sha256": "dfdbab8bea085dfa0755e61b1952ee7991d663055c1f58b715997af751260bc5"
  },
  {
    "path": "pi4/lib/hioc/inventory.py",
    "sha256": "4dad543d46c62a3335776d239f983082574361979200379990cf6c2ddfa3fb7e",
    # PE-6.3 intentionally preserved this exact historical runtime (two-line
    # compatibility-output difference); targeted ownership API is identical.
    "compatible_sha256": "df1dc4e2de7d8d77b54acdcb3f340281ead6cc03d74a73ad59b2864b03564503"
  },
  {
    "path": "pi4/lib/hioc/__init__.py",
    "sha256": "5052b317d5f9fa47aba366a41393caac93406ea63f98f047783bbb2e70e221b2"
  }
]

PROTECTED = ('state/inventory/assets.json','state/inventory/assets_status.json',
             'state/inventory/assets_transaction_status.json','config/pe7_availability.json',
             'state/incidents/pe7.json')


class Stop(ValueError):
    pass


class DependencyDrift(Stop):
    def __init__(self, bindings):
        super().__init__('SOURCE_DEPENDENCY_DRIFT')
        self.bindings = bindings


def dependency_bindings(snapshots):
    """Exact source or one documented, tested historical inventory identity.

    No general AST/substring/unchecked digest allowance. Both identities remain
    read-only and the complete observed snapshots are frozen in the journal.
    """
    report=[]
    for entry in DEPENDENCIES:
        path=entry['path']; snapshot=snapshots[path]
        actual=snapshot.get('sha256') if snapshot.get('exists') else None
        if actual==entry['sha256']:
            binding='SOURCE_EXACT'
        elif actual is not None and actual==entry.get('compatible_sha256'):
            binding='PE63_PRESERVED_INVENTORY_EXACT'
        else:
            binding='MISMATCH' if actual is not None else 'ABSENT_OR_UNSAFE'
        report.append(dict(path=path,actual_sha256=actual,binding=binding))
    return report


def require(condition, code):
    if not condition:
        raise Stop(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    result = subprocess.run(['/usr/bin/git','--no-optional-locks','--no-replace-objects',*args],cwd=SOURCE,
        env={'PATH':'/usr/bin:/bin','HOME':'/home/jazofv1','LANG':'C.UTF-8','GIT_OPTIONAL_LOCKS':'0'},
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
    require(result.returncode==0,'SOURCE_GIT_FAILED')
    return result.stdout


def source_gate():
    require(SOURCE.resolve()==SOURCE and Path.cwd()==SOURCE,'SOURCE_ROOT')
    require(git('rev-parse','--show-toplevel').strip()==os.fsencode(SOURCE) and
        git('branch','--show-current').strip()==b'main' and
        git('rev-parse','HEAD').strip()==BASE.encode() and
        git('rev-parse','origin/main').strip()==BASE.encode() and
        git('remote','get-url','origin').strip()==b'https://github.com/jorgeazofeifa-creator/hioc.git' and
        not git('status','--porcelain=v1','--untracked-files=all'),'SOURCE_BASELINE')
    git('merge-base','--is-ancestor',BASE,PAYLOAD)
    raw=git('show',BASE+':'+PRIMITIVES)
    require(sha(raw)==PRIMITIVES_SHA,'PRIMITIVES_IDENTITY')
    primitive=types.ModuleType('pe74_accepted_filesystem');primitive.__file__=str(SOURCE/PRIMITIVES)
    exec(compile(raw,PRIMITIVES,'exec'),primitive.__dict__)
    primitive.TX=TX
    payload={}
    for entry in DELTA:
        path=entry['path'];raw=git('show',PAYLOAD+':'+path)
        require(sha(raw)==entry['sha256'] and git('rev-parse',PAYLOAD+':'+path).strip().decode()==entry['git_blob'],
            'PAYLOAD_IDENTITY')
        compile(raw,path,'exec');payload[path]=raw
    return primitive,payload


def disabled():
    # Read-only live guards: no stop/kill/restart/cron edit. The operator must
    # exclude concurrent manual PE7 launches and other deployments throughout.
    result=subprocess.run(['/usr/bin/crontab','-l'],capture_output=True,timeout=10)
    require(result.returncode==0 and len(result.stdout)<=65536,'SCHEDULER_UNAVAILABLE')
    terms=(b'--pe7-cycle',b'--pe7-initialize',b'hioc-availability-adapter',b'hioc-submit-targeted-network',b'hioc-qualify-targeted-network')
    require(not any(term in line for line in result.stdout.splitlines() if not line.lstrip().startswith(b'#') for term in terms),'PE7_SCHEDULED')
    processes=subprocess.check_output(['/usr/bin/ps','-eo','args'],timeout=10)
    require(len(processes)<=1048576 and not any(term in processes for term in terms),'PE7_ACTIVE')
    ports=subprocess.check_output(['/usr/bin/ss','-H','-ltn','sport = :18443'],timeout=10)
    require(not ports.strip(),'PORT_18443_BUSY')
    return sha(result.stdout)


@contextlib.contextmanager
def common_mutex(fs):
    # Reuse existing accepted delivery mutex. Do not create or replace it.
    with fs.directory('backups') as parent:
        fd=os.open('.pe73-delivery.lock',os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
        try:
            fs.security(os.fstat(fd),mode=0o600,fd=fd)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            named=os.stat('.pe73-delivery.lock',dir_fd=parent,follow_symlinks=False)
            held=os.fstat(fd)
            require((named.st_dev,named.st_ino)==(held.st_dev,held.st_ino),'DELIVERY_LOCK_DRIFT')
            yield
            named=os.stat('.pe73-delivery.lock',dir_fd=parent,follow_symlinks=False)
            require((named.st_dev,named.st_ino)==(held.st_dev,held.st_ino),'DELIVERY_LOCK_DRIFT')
        finally:
            os.close(fd)


class Delivery:
    def __init__(self,fs,payload,observe=disabled,mutex=common_mutex,fault=lambda stage:None):
        self.fs,self.payload,self.observe,self.mutex,self.fault=fs,payload,observe,mutex,fault
        self.old={e['path']:e for e in BASELINE}
        self.delta={e['path']:e for e in DELTA}
        self.paths={**self.old,**self.delta}

    def snapshot(self):
        return {p:self.fs.snapshot(p,e['mode']) for p,e in self.paths.items()}

    def private_snapshot(self):
        return {p:self.fs.snapshot(p) for p in PROTECTED}

    def dependency_snapshot(self):
        out={}
        for entry in DEPENDENCIES:
            path=entry['path']
            try:
                out[path]=self.fs.snapshot(path)
            except Exception:
                # Site-specific filesystem/ACL failures still deny admission.
                # Report only fixed path names and safe hashes for all rows.
                out[path]={'exists':False}
        bindings=dependency_bindings(out)
        if any(row['binding'] in ('MISMATCH','ABSENT_OR_UNSAFE') for row in bindings):
            raise DependencyDrift(bindings)
        return out

    def initial(self):
        require(not self.fs.transaction_present(),'TRANSACTION_EXISTS_NO_RETRY')
        observed=self.snapshot()
        for p,e in self.old.items():
            require(observed[p]['exists'] and observed[p]['sha256']==e['sha256'],'ACCEPTED_PAYLOAD_DRIFT')
        for p,e in self.delta.items():
            require(observed[p]['exists']==e['replace'],'NEW_PATH_COLLISION')
            # Previous qualified primitive uses this fixed staging basename.
            temp=str(PurePosixPath(p).parent/('.pe73-delivery-'+PurePosixPath(p).name))
            require(not self.fs.snapshot(temp)['exists'],'STALE_STAGING_PATH')
            require(sha(self.payload[p])==e['sha256'],'PAYLOAD_IDENTITY')
        private=self.private_snapshot()
        asset=private[PROTECTED[0]]
        require(asset['exists'],'ASSET_STORE_MISSING')
        raw=self.fs.read(PROTECTED[0],asset['identity']['mode'])
        require(sha(raw)==asset['sha256'],'ASSET_STORE_DRIFT')
        info=json.loads(raw)
        require(info.get('schema_version')=='1.0' and info.get('asset_count')==0 and info.get('assets')=={},'ASSET_STORE_CHANGED')
        require(not private['config/pe7_availability.json']['exists'] and not private['state/incidents/pe7.json']['exists'],'PE7_STATE_NOT_DISABLED_BASELINE')
        return dict(runtime=observed,protected=private,dependencies=self.dependency_snapshot(),scheduler=self.observe())

    def check(self,record):
        expected={**record['before']['runtime'],**record['installed'],**record['restored']}
        require(self.snapshot()==expected,'RUNTIME_IDENTITY_DRIFT')
        require(self.private_snapshot()==record['before']['protected'],'PROTECTED_STATE_DRIFT')
        require(self.dependency_snapshot()==record['before']['dependencies'],'SOURCE_DEPENDENCY_IDENTITY_DRIFT')
        require(self.observe()==record['before']['scheduler'],'SCHEDULER_DRIFT')

    def journal(self,record):
        self.fs.journal(record)

    @staticmethod
    def name(kind,path):
        return TX+'/'+kind+'-'+path.replace('/','_')

    def deliver(self,authority):
        require(authority=='PE74_DISABLED_SOURCE_DELIVERY_APPROVED','AUTHORIZATION_REQUIRED')
        # No write before both checks. The existing mutex is never created here.
        self.initial()
        with self.mutex(self.fs):
            before=self.initial()
            self.fs.mkdir_tx()
            record=dict(version=1,payload=PAYLOAD,authorization=authority,state='PREPARING',
                        before=before,installed={},restored={},pending=None)
            self.journal(record)
            for p,e in self.delta.items():
                if e['replace']:
                    raw=self.fs.read(p,e['mode'])
                    require(sha(raw)==self.old[p]['sha256'],'BACKUP_SOURCE_DRIFT')
                    self.fs.write_new(self.name('original',p),raw)
                self.fs.write_new(self.name('staged',p),self.payload[p])
            record['state']='INSTALLING';self.check(record);self.journal(record)
            for p,e in self.delta.items():
                raw=self.fs.read(self.name('staged',p))
                require(sha(raw)==e['sha256'],'STAGED_BYTES_DRIFT')
                self.check(record)
                record['pending']=p;self.journal(record);self.fault('before_publish')
                after=self.fs.publish(p,raw,before['runtime'][p],e['mode'])
                self.fault('after_publish')
                record['installed'][p]=after;record['pending']=None;self.check(record);self.journal(record)
            record['state']='DELIVERED_DISABLED';self.check(record);self.journal(record)
            return self.receipt(record)

    def load(self):
        require(self.fs.transaction_present(),'TRANSACTION_ABSENT')
        value=json.loads(self.fs.read(TX+'/journal.json'))
        require(value['version']==1 and value['payload']==PAYLOAD and
                value['authorization']=='PE74_DISABLED_SOURCE_DELIVERY_APPROVED','JOURNAL_IDENTITY')
        require(set(value['before']['runtime'])==set(self.paths) and
                set(value['installed'])<=set(self.delta) and set(value['restored'])<=set(value['installed']),'JOURNAL_SCOPE')
        return value

    def receipt(self,record):
        return dict(result=record['state'],payload=PAYLOAD,transaction=TX,
                   installed=len(record['installed']),restored=len(record['restored']),pending=record['pending'] is not None,
                   journal_sha256=sha(self.fs.read(TX+'/journal.json')),
                   dependency_bindings=dependency_bindings(record['before']['dependencies']),production_activation=False,
                   recurring_activation=False,asset_migration=False,automatic_retry=False)

    def verify(self):
        record=self.load()
        require(record['pending'] is None and record['state']=='DELIVERED_DISABLED' and
                set(record['installed'])==set(self.delta) and not record['restored'],'DELIVERY_NOT_CONFIRMED')
        self.check(record)
        for p,e in self.delta.items():
            require(record['installed'][p]['sha256']==e['sha256'],'JOURNAL_PAYLOAD_DRIFT')
            if e['replace']:
                require(sha(self.fs.read(self.name('original',p)))==self.old[p]['sha256'],'BACKUP_DRIFT')
        return self.receipt(record)

    def rollback(self,authority):
        require(authority=='PE74_DISABLED_SOURCE_ROLLBACK_APPROVED','ROLLBACK_AUTHORIZATION_REQUIRED')
        with self.mutex(self.fs):
            record=self.load()
            require(record['pending'] is None and record['state'] in ('DELIVERED_DISABLED','INSTALLING') and
                    not record['restored'],'MANUAL_UNCERTAINTY_REVIEW_REQUIRED')
            self.check(record)
            for p in record['installed']:
                e=self.delta[p]
                require(record['installed'][p]['sha256']==e['sha256'],'JOURNAL_PAYLOAD_DRIFT')
                if e['replace']:
                    require(sha(self.fs.read(self.name('original',p)))==self.old[p]['sha256'],'BACKUP_DRIFT')
            record['state']='ROLLING_BACK';record['rollback_authorization']=authority;self.journal(record)
            for p in reversed(list(self.delta)):
                if p not in record['installed']:continue
                e=self.delta[p];self.check(record);record['pending']=p;self.journal(record)
                if e['replace']:
                    after=self.fs.publish(p,self.fs.read(self.name('original',p)),record['installed'][p],e['mode'])
                else:
                    self.fs.remove_installed(p,record['installed'][p],e['mode']);after=self.fs.snapshot(p)
                record['restored'][p]=after;record['pending']=None;self.check(record);self.journal(record)
            record['state']='ROLLED_BACK';self.check(record);self.journal(record);return self.receipt(record)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('assess','deliver','verify','rollback'),default='assess',nargs='?')
    parser.add_argument('--authorization')
    args=parser.parse_args()
    try:
        require(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000 and socket.gethostname()=='nutandpihole','TARGET_IDENTITY')
        primitive,payload=source_gate();controller=Delivery(primitive.NativeFS(HOME),payload)
        if args.action=='assess':
            before=controller.initial();result=dict(result='READY_DISABLED_SOURCE_DELIVERY',production_mutated=False,
                dependency_bindings=dependency_bindings(before['dependencies']))
        elif args.action=='deliver':result=controller.deliver(args.authorization)
        elif args.action=='verify':result=controller.verify()
        else:result=controller.rollback(args.authorization)
        print(json.dumps(result,sort_keys=True),flush=True);return 0
    except (Exception,KeyboardInterrupt) as error:
        code=getattr(error,'code',str(error) if isinstance(error,Stop) else type(error).__name__)
        result=dict(result='STOP_NO_AUTOMATIC_RETRY',error=code,transaction=TX,
                    production_activation=False,mutation='REVIEW_TRANSACTION_IF_PRESENT')
        if isinstance(error,DependencyDrift):result['dependency_bindings']=error.bindings
        print(json.dumps(result,sort_keys=True),flush=True)
        return 1


if __name__=='__main__': raise SystemExit(main())

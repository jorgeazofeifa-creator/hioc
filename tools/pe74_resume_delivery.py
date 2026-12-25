#!/usr/bin/env python3
"""Deliver exactly the two native-tested T07 files disabled; separate immutable journal."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import time
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
CANDIDATE='623704bf79da99434c0af48ee402e411fe4c6d4f'
OLD_RUNNER='1e35820f3e6875c081ad16444ba52cb1867d9a82'
OLD_SHA='2c22ddfbb2d2d75223fe0e8151b62664cddc849d71cac40b62c930596ed52178'
OLD_JOURNAL='b0547f4f537f7119247fd531c9c108d8cf1ff4bc22b84e202ac7e248aae1f3b4'
TX='backups/pe74-resume-delivery-v1'
FILES={
 'pi4/lib/hioc/availability.py':(0o600,'8b10bf0ced9e280a0d634fe4ec0082d6f267c1a5fd8c8abcae34e5660b2ba54d','3621855c96272210d440633358bb12313458bee9cced583be507e99b5dcc24c1'),
 'pi4/bin/hioc-incident-engine-v2.py':(0o755,'6e9ec9d591ae2e48d19825c095aceb54542405329c842e271a367094475ffffe','ac6c9cb4b58c618a0b2ab1113ca595a3990ee2ab26dead7ee75643dbd597fc49'),
}
STATE={
 'state/inventory/assets.json':'cd86a9376013de6309cbc4c1c52c1d67bb4a1df0bb14aa239cd92e34c4c94155',
 'state/incidents/pe7.json':'c7e0a506cc9d3946422ce02fcde36a911201238db023f3e809eec5b1ed4c5eb3',
 'state/incidents/pe7/observations.json':'82ec9109e309637cd8bf07eea0c0d753e598d1c64786043fc1a4ae6d11747cee',
}
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=20)
def name(kind,path):return TX+'/'+kind+'-'+path.replace('/','_')

@contextlib.contextmanager
def state_locks():
    paths=['/tmp/hioc-assets.lock','/tmp/hioc-incident-engine.lock','/tmp/hioc-pe7-observations.lock']
    descriptors=[]
    def verify():
        for path,fd in zip(paths,descriptors):
            a=os.fstat(fd);b=os.stat(path,follow_symlinks=False)
            need(stat.S_ISREG(a.st_mode) and a.st_uid==a.st_gid==1000 and a.st_nlink==1
                 and stat.S_IMODE(a.st_mode) in (0o600,0o644)
                 and (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino),'STATE_LOCK_UNSAFE')
    try:
        for path in paths:descriptors.append(os.open(path,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK))
        verify()
        end=time.monotonic()+120
        while True:
            held=[]
            try:
                for fd in descriptors:
                    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);held.append(fd)
                break
            except BlockingIOError:
                for fd in reversed(held):fcntl.flock(fd,fcntl.LOCK_UN)
                need(time.monotonic()<end,'STATE_LOCK_BUSY_NO_CHANGE')
                time.sleep(.2)
        verify();yield verify;verify()
    finally:
        for fd in reversed(descriptors):os.close(fd)

class Delivery:
    def __init__(self,fs,controller,prior,payload,observe,dependency,locks=state_locks):
        self.fs,self.controller,self.prior,self.payload=fs,controller,prior,payload
        self.observe,self.dependency,self.locks=observe,dependency,locks

    def state(self):
        out={p:self.fs.snapshot(p) for p in set(STATE)|{'state/inventory/assets_status.json','state/inventory/assets_transaction_status.json','config/pe7_availability.json'}}
        need(all(out[p].get('sha256')==h for p,h in STATE.items()) and not out['config/pe7_availability.json']['exists']
             and all(out[p]['exists'] for p in ('state/inventory/assets_status.json','state/inventory/assets_transaction_status.json')),'STATE_BASELINE_DRIFT')
        return out

    def preflight(self):
        need(not self.fs.transaction_present(),'TRANSACTION_EXISTS_NO_RETRY')
        before=self.controller.snapshot()
        need(before==self.prior['runtime'],'PRIOR_RUNTIME_DRIFT')
        for path,(mode,old,new) in FILES.items():
            need(before[path]['sha256']==old and sha(self.payload[path])==new,'PAYLOAD_DRIFT')
            temp=str(PurePosixPath(path).parent/('.pe73-delivery-'+PurePosixPath(path).name))
            need(not self.fs.snapshot(temp)['exists'],'STALE_STAGING_PATH')
        protected=self.state()
        self.check(before,protected,{})
        return before,protected

    def check(self,before,protected,installed):
        need(self.controller.snapshot()=={**before,**installed},'RUNTIME_DRIFT')
        need(self.state()==protected,'PROTECTED_STATE_DRIFT')
        need(self.observe()==self.prior['scheduler'],'SCHEDULER_DRIFT')
        need(self.dependency()==self.prior['dependencies'],'DEPENDENCY_DRIFT')
        need(sha(self.fs.read('backups/pe74-source-delivery-v1/journal.json'))==OLD_JOURNAL,'PRIOR_JOURNAL_DRIFT')

    def deliver(self,mutex):
        with mutex(self.fs),self.locks() as verify_locks:
            before,protected=self.preflight()
            self.fs.mkdir_tx()
            journal=dict(version=1,candidate=CANDIDATE,prior_journal_sha256=OLD_JOURNAL,
                         state='PREPARING',before=before,protected=protected,installed={},pending=None)
            self.fs.journal(journal)
            for path,(mode,old,new) in FILES.items():
                raw=self.fs.read(path,mode)
                need(sha(raw)==old,'BACKUP_DRIFT')
                self.fs.write_new(name('original',path),raw)
                self.fs.write_new(name('staged',path),self.payload[path])
            journal['state']='INSTALLING';self.fs.journal(journal)
            for path,(mode,old,new) in FILES.items():
                verify_locks();self.check(before,protected,journal['installed'])
                raw=self.fs.read(name('staged',path))
                need(sha(raw)==new,'STAGED_DRIFT')
                journal['pending']=path;self.fs.journal(journal)
                journal['installed'][path]=self.fs.publish(path,raw,before[path],mode)
                journal['pending']=None;self.fs.journal(journal)
            verify_locks();self.check(before,protected,journal['installed'])
            for path,(mode,old,new) in FILES.items():
                need(sha(self.fs.read(name('original',path)))==old and
                     journal['installed'][path]['sha256']==new,'FINAL_READBACK_DRIFT')
            journal['state']='DELIVERED_DISABLED';self.fs.journal(journal)
            return self.verify()

    def verify(self):
        j=json.loads(self.fs.read(TX+'/journal.json'))
        need(j['version']==1 and j['candidate']==CANDIDATE and j['prior_journal_sha256']==OLD_JOURNAL
             and j['state']=='DELIVERED_DISABLED' and j['pending'] is None and set(j['installed'])==set(FILES)
             and j['before']==self.prior['runtime'],'JOURNAL_NOT_CONFIRMED')
        self.check(j['before'],j['protected'],j['installed'])
        for path,(mode,old,new) in FILES.items():
            need(sha(self.fs.read(name('original',path)))==old and
                 sha(self.fs.read(name('staged',path)))==new and j['installed'][path]['sha256']==new,'FINAL_READBACK_DRIFT')
        return dict(result='T07_CORRECTION_DELIVERED_DISABLED',candidate=CANDIDATE,installed=2,
                    journal_sha256=sha(self.fs.read(TX+'/journal.json')),protected_state_unchanged=True,
                    recurring_activation=False,notifications=False,ha_restart=False,automatic_retry=False)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('deliver','verify'));args=parser.parse_args()
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    raw=git('show',OLD_RUNNER+':tools/pe74_source_delivery.py')
    need(sha(raw)==OLD_SHA,'PRIOR_RUNNER_DRIFT')
    d=types.ModuleType('prior_delivery');exec(compile(raw,'prior_delivery','exec'),d.__dict__)
    primitive,old_payload=d.source_gate()
    fs=primitive.NativeFS(d.HOME);controller=d.Delivery(fs,old_payload)
    record=controller.load();receipt=controller.receipt(record)
    need(receipt['journal_sha256']==OLD_JOURNAL and receipt['result']=='DELIVERED_DISABLED' and receipt['installed']==7
         and not receipt['pending'] and receipt['restored']==0,'PRIOR_DELIVERY_DRIFT')
    prior=dict(runtime={**record['before']['runtime'],**record['installed']},
               scheduler=record['before']['scheduler'],dependencies=record['before']['dependencies'])
    payload={}
    for path,(_,old,new) in FILES.items():
        raw=git('show',CANDIDATE+':'+path);need(sha(raw)==new,'CANDIDATE_DRIFT');compile(raw,path,'exec');payload[path]=raw
    primitive.TX=TX
    c=Delivery(fs,controller,prior,payload,d.disabled,controller.dependency_snapshot)
    if args.action=='deliver':return c.deliver(d.common_mutex)
    with d.common_mutex(fs),state_locks():return c.verify()

if __name__=='__main__':
    try:
        result=main()
    except (Exception,KeyboardInterrupt) as e:
        result=dict(result='STOP_T07_DELIVERY_REVIEW_REQUIRED',error=str(e) if isinstance(e,Stop) else type(e).__name__,
                    transaction=TX,automatic_retry=False,recurring_activation=False)
        print(json.dumps(result,sort_keys=True),flush=True)
        raise SystemExit(1)
    print(json.dumps(result,sort_keys=True),flush=True)

#!/usr/bin/env python3
"""Resolve nine retained metadata exceptions only; no live state mutation."""
import hashlib,json,os,stat,subprocess,sys,types
from pathlib import Path
ROOT=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
REF='10749acfcf2add6ce1a4d20b650db2917da8de79'
SHA='f95e118aa437cdd39300109c63b2c0dc304471623ae44fe33f642b566298cb06'
REVIEW='9f78b22e58d4a985fc422670f7cd3bd989cc3553231873fd09986847da7420e2'
class Stop(ValueError):pass
def need(x,c):
    if not x:raise Stop(c)
def sha(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=25)
def absent(a,b):
    need(a is None and b is not None and b.fp is None and b.sha256 is None and b.control is None,'OPTIONAL_PATH_NOT_ABSENT')
def lock_birth(a,b):
    need(a is None and b is not None and b.fp is not None and b.sha256 is None and b.control is None,'LOCK_BIRTH_NOT_CONFIRMED')
    f=b.fp
    need(stat.S_ISREG(f[2]) and stat.S_IMODE(f[2])==0o600 and f[3:5]==(1000,1000) and f[5]==1 and f[6]==0,'LOCK_METADATA_UNSAFE')
def main():
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_BASELINE')
    raw=git('show',REF+':tools/pe75_notification_evidence_review.py');need(sha(raw)==SHA,'PRIOR_REVIEW_SOURCE_DRIFT')
    r=types.ModuleType('pe75_notification_retained_review');sys.modules[r.__name__]=r
    exec(compile(raw,'pe75_notification_evidence_review.py','exec'),r.__dict__)
    v=r.load(r.V3,'tools/pe75_notification_session_v3.py',r.V3_SHA)
    q=v.source_module(v.QREF,'tools/pe75_recurring_qualification.py',v.QSHA)
    p=q.load(BASE,'tools/pe74_bounded_prepare.py','b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff')
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    n=q.load('7703b6ef621493b131b2bdbf6ef371589ca5a72d','tools/pe75_natural_cycle_review.py','a5e96e942aa2b2873e781246d597d5c63e5f138e0047b3b1270fd1138a39ef90')
    findings=[]
    for control,digest,count,haslock in ((v.PRIOR_CONTROL,v.PRIOR_PI3,12,False),(v.CONTROL,r.RECEIPT,24,True)):
        q.CONTROL=control;q.directory();n.CONTROL=control
        raw=q.read(control/'receipt.json');receipt=json.loads(raw)
        need(sha(raw)==digest and canonical(receipt)==raw,'RECEIPT_DRIFT')
        a=n.retained_capture(q.read,'before',receipt['before_capture_sha256'],ev)
        b=n.retained_capture(q.read,'after',receipt['after_capture_sha256'],ev)
        diff=p.compare(ev,a,b,None)
        for row in diff:row['allowed']=False
        need(len(diff)==count and canonical(diff)==canonical(receipt['differences']),'CAPTURE_DRIFT')
        keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
        exceptions=set()
        for row in diff:
            key=keys[row['object_sha256']];ap=a._objects.get(key);bp=b._objects.get(key)
            f=n.classify(key,ap,bp,ev)
            need(f['disposition']!='UNEXPECTED_PROTECTED_CHANGE','PROTECTED_CHANGE')
            if f['disposition']!='UNADJUDICATED_EXCEPTION':continue
            exceptions.add(key)
            if key==('locks','/tmp/hioc-pe7-observations.lock') and haslock:
                lock_birth(ap,bp)
                disposition='NATIVE_OBSERVATION_LOCK_CREATION_METADATA_COMPATIBLE'
            else:
                need(key[0]=='configuration' and Path(key[1]).parent==control and Path(key[1]).name in ('qualification.py','window.json','journal.json','guard.lock'),'UNKNOWN_EXCEPTION')
                absent(ap,bp);disposition='OPTIONAL_PATH_ABSENCE_CORROBORATED'
            findings.append(dict(session=control.name,artifact=Path(key[1]).name,object_sha256=row['object_sha256'],disposition=disposition,exclusive_writer_proven=False))
        expected={('configuration',str(control/name)) for name in ('qualification.py','window.json','journal.json','guard.lock')}
        if haslock:expected.add(('locks','/tmp/hioc-pe7-observations.lock'))
        need(exceptions==expected,'EXCEPTION_SET_DRIFT')
    # Bind the actual existing native constructor and lock owner to the disabled
    # delivery journal, without importing/executing the adapter or creating a lock.
    f=q.load(BASE,'tools/hioc-pe73-pi3-delivery.py','76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2')
    fs=f.NativeFS(ROOT);raw=fs.read('backups/pe75-recurring-delivery-v1/journal.json');need(sha(raw)==q.JOURNAL_SHA,'DELIVERY_DRIFT');record=json.loads(raw)
    for group in (record['installed'],record['protected']['dependencies']):
        need({k:fs.snapshot(k) for k in group}==group,'RUNTIME_DRIFT')
    adapter=ROOT/'pi4/bin/hioc-availability-adapter.py';obs=ROOT/'pi4/lib/hioc/availability_observation.py'
    need(b"ObservationStore(args.home,Path('/tmp/hioc-pe7-observations.lock'))" in adapter.read_bytes() and b'with AssetLock(self.lock_path, shared=False):' in obs.read_bytes(),'OBSERVATION_LOCK_SOURCE_DRIFT')
    need(sha(q.cron())==q.CRON_SHA and not os.path.lexists(q.CONFIG) and not os.path.lexists(v.OLD/'activation.json') and q.port_clear(),'DISABLED_SCOPE_DRIFT')
    return dict(result='PE75_NOTIFICATION_METADATA_EXCEPTIONS_CORROBORATED',prior_review_sha256=REVIEW,reviewed=9,optional_absences=8,observation_lock_metadata_compatible=1,findings=findings,unadjudicated_exceptions_remaining=0,exclusive_writer_proven=False,protected_acceptance=False,recipient_delivery_original='FAILED_OWNER_REPORTED',production_mutated=False,recurring_activation=False)
if __name__=='__main__':
    try:
        r=main();print(canonical(r|dict(review_sha256=sha(canonical(r)))).decode(),flush=True)
    except Exception as e:
        print(canonical(dict(result='STOP_PE75_NOTIFICATION_PROTECTION_REVIEW',error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)).decode(),flush=True)
        raise SystemExit(1)

#!/usr/bin/env python3
"""Independent read-only verification of three completed native cron cycles.
Retains metadata distinctions; no proof of independent producer writer identity.
No live capture, source collection, evaluation, scheduler or HA changes.
"""
import collections,hashlib,json,os,stat,subprocess,sys,types
from pathlib import Path

ROOT=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
CONTROL=ROOT/'hioc_pe75_recurring_v1'
BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
RELEASE='a2e0a096332123d25f0391eb91cfa0585e6d7717'
RUNNER='e65cc039a1873c3408f6d5fea1adf4d136cfb4db10d2c4f007f94ff30934e11f'
RECEIPT='94fd3e534961f312ca2d2ad9ea5b91d126234d5ed7bc7af8dc73585a2aa6467b'
BEFORE='b6f23785f56882767e267096ad6038162202f9beb5ab5d0b981a1370d53d3c15'
AFTER='d551e005203536e3d2155b37d89c9cd7e897f949f583e658040a63509c66ab73'
DELIVERY='def5d8a1e75cc068397c3cdc7ec4fb3504c40db95282c2e5c0800e1f176c3c4c'
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=25)
def load(ref,path,expected):
    raw=git('show',ref+':'+path);need(sha(raw)==expected,'SOURCE_MODULE_DRIFT')
    m=types.ModuleType('review_'+Path(path).stem);m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,path,'exec'),m.__dict__);return m

def retained_capture(read,label,expected,ev):
    index=json.loads(read(CONTROL/(label+'.json')))
    need(set(index)=={'parts','sha256','size'} and index['sha256']==expected and 0<index['size']<=16777216 and 0<len(index['parts'])<=32,'CAPTURE_INDEX')
    chunks=[]
    for i,part in enumerate(index['parts']):
        name=f'{label}.part-{i:02d}'
        need(part['name']==name,'CAPTURE_PART_NAME')
        raw=read(CONTROL/name);need(0<len(raw)<=524288 and sha(raw)==part['sha256'],'CAPTURE_PART_DRIFT')
        chunks.append(raw)
    raw=b''.join(chunks);need(len(raw)==index['size'] and sha(raw)==expected,'CAPTURE_DIGEST')
    value=json.loads(raw);need(canonical(value)==raw,'CAPTURE_CANONICAL')
    objects=ev._flatten(value);need(ev._pe5_endpoint_observation(objects)['security_status']=='PASS','CAPTURE_ENDPOINT_SECURITY')
    return types.SimpleNamespace(_objects=objects)

def safe(fp):
    return fp is not None and (stat.S_ISREG(fp[2]) or stat.S_ISDIR(fp[2])) and fp[3:5] in ((1000,1000),(0,0)) and not stat.S_IMODE(fp[2])&0o022 and (stat.S_ISDIR(fp[2]) or fp[5]==1)
def compatible(a,b):
    return safe(a) and safe(b) and a[0]==b[0] and a[2:5]==b[2:5] and (stat.S_ISREG(b[2]) or a[1]==b[1])
def classify(key,before,after,ev):
    cat,path=key
    a=before.fp if before else None;b=after.fp if after else None
    artifact,_,writer,_=ev._authority(key,'UNRESOLVED_'+sha(canonical(key))[:12])
    rel=Path(path).name
    fields=('device','inode','mode','uid','gid','links','size','mtime','ctime')
    changed=[f for i,f in enumerate(fields) if a is not None and b is not None and a[i]!=b[i]]
    private_names={'qualification.py','window.json','backend.json','journal.json','cycle.lock','guard.lock'}
    incident_names={'active.json','history.json','summary.json','timeline.json','latest_event.json','pe7.json','pe7','observations.json'}
    protected_paths={str(ROOT/'state/inventory'/n) for n in ('assets.json','assets_status.json','assets_transaction_status.json')}
    if cat in ('code','schedule','user_crontab') or path in protected_paths:
        disposition='UNEXPECTED_PROTECTED_CHANGE'
    elif cat=='configuration' and Path(path).parent==CONTROL and rel=='activation.json' and a is None and b is None:
        artifact='TEMPORARY_ACTIVATION_ABSENT';disposition='WINDOW_ABSENCE_CORROBORATED'
    elif cat=='configuration' and Path(path).parent==CONTROL and rel in private_names and a is None and safe(b) and b[3:5]==(1000,1000) and stat.S_ISREG(b[2]) and stat.S_IMODE(b[2])==0o600:
        artifact='WINDOW_'+rel.upper().replace('.','_').replace('-','_');disposition='WINDOW_ARTIFACT_METADATA_CORROBORATED'
    elif (cat=='runtime_root' or cat=='configuration' and path==str(ROOT/'config')) and compatible(a,b) and stat.S_ISDIR(b[2]):
        disposition='WINDOW_DIRECTORY_METADATA_CORROBORATED'
    elif cat=='producer_state' and compatible(a,b) and (path==str(ROOT/'state/incident_engine_status.json') or path==str(ROOT/'state/incidents') or (Path(path).parent in (ROOT/'state/incidents',ROOT/'state/incidents/pe7') and rel in incident_names)):
        artifact='INCIDENT_'+rel.upper().replace('.','_');disposition='INCIDENT_WRITER_METADATA_COMPATIBLE'
    elif cat in ('producer_state','historical_journals','locks') and compatible(a,b):
        disposition='CONCURRENT_PRODUCER_METADATA_COMPATIBLE'
    elif cat in ('producer_state','historical_journals') and a is None and safe(b):
        disposition='NEW_CONCURRENT_OBJECT_METADATA_ONLY'
    else:disposition='UNADJUDICATED_EXCEPTION'
    return dict(category=cat,artifact=artifact,object_sha256=sha(canonical(key)),declared_writer=writer,changed_fields=changed,disposition=disposition,writer_attribution_inferred=False)

def main():
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_BASELINE')
    q=load(RELEASE,'tools/pe75_recurring_qualification.py',RUNNER)
    p=load(BASE,'tools/pe74_bounded_prepare.py','b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff')
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    f=load(BASE,'tools/hioc-pe73-pi3-delivery.py','76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2')
    fs=f.NativeFS(ROOT)
    q.directory();need(sha(q.read(CONTROL/'qualification.py'))==RUNNER,'INSTALLED_QUALIFICATION_DRIFT')
    raw=q.read(CONTROL/'receipt.json');r=json.loads(raw)
    need(sha(raw)==RECEIPT and canonical(r)==raw and r['result']=='PE75_THREE_NATURAL_CYCLES_PASS' and r['error'] is None and r['completed_cycles']==3 and len(r['differences'])==23 and r['before_capture_sha256']==BEFORE and r['after_capture_sha256']==AFTER and r['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED','RECEIPT_SCOPE')
    need(all(r[k] is True for k in ('cron_restored','activation_disabled','engine_config_removed')) and all(r[k] is False for k in ('notifications','recurring_activation','automatic_retry')),'QUALIFICATION_SCOPE')
    window=q.obj(CONTROL/'window.json');rows=r['rows'];q.validate_series(rows,window)
    need(window['last']==window['first']+2 and window['first']==29970955,'WINDOW_DRIFT')
    need(not os.path.lexists(CONTROL/'stop.json'),'STOP_PRESENT')
    for row in rows:
        slot=row['slot'];need(q.obj(CONTROL/f'slot-{slot}.json')==row and q.read(CONTROL/f'attempt-{slot}')==b'reserved','CYCLE_RECEIPT_DRIFT')
        child=q.obj(CONTROL/f'output-{slot}.json')
        need(child['returncode']==0 and q.outcome(child['stdout'].encode())==row['receipt_sha256'] and row['states']==['AVAILABLE','NOT_MONITORED'] and row['revisions']==[9,7],'CYCLE_OUTPUT_DRIFT')
    def disabled():
        need(q.cron()==q.read(CONTROL/'cron.before') and sha(q.cron())==q.CRON_SHA and q.replace_line(q.read(CONTROL/'cron.before'))==q.read(CONTROL/'cron.qualification') and not os.path.lexists(q.CONFIG) and not os.path.lexists(CONTROL/'activation.json') and q.port_clear(),'CURRENT_DISABLED_SCOPE')
    disabled()
    raw=fs.read('backups/pe75-recurring-delivery-v1/journal.json');need(sha(raw)==DELIVERY,'DELIVERY_RECEIPT_DRIFT')
    record=json.loads(raw)
    def runtime():
        for group in (record['installed'],record['protected']['dependencies']):
            need({key:fs.snapshot(key) for key in group}==group,'RUNTIME_DEPENDENCY_DRIFT')
    runtime()
    last=rows[-1];need(q.cycle_report(last['slot'],last['receipt_sha256'])==last,'FINAL_EVALUATION_OR_OUTBOX_DRIFT')
    a=retained_capture(q.read,'before',BEFORE,ev);b=retained_capture(q.read,'after',AFTER,ev)
    diff=p.compare(ev,a,b,None)
    for row in diff:row['allowed']=False
    need(canonical(diff)==canonical(r['differences']),'CAPTURE_DIFFERENCE_DRIFT')
    keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    findings=[classify(keys[x['object_sha256']],a._objects.get(keys[x['object_sha256']]),b._objects.get(keys[x['object_sha256']]),ev) for x in diff]
    runtime();disabled()
    exception=[x for x in findings if x['disposition'] in ('UNADJUDICATED_EXCEPTION','UNEXPECTED_PROTECTED_CHANGE')]
    report=dict(result='PE75_NATURAL_CYCLE_READ_ONLY_REVIEW_PASS' if not exception else 'PE75_NATURAL_CYCLE_PROTECTION_REVIEW_REQUIRED',receipt_sha256=RECEIPT,verified_cycles=3,one_source_epoch=True,distinct_samples=6,intervals_seconds=[round((y['start_ns']-x['start_ns'])/1e9,3) for x,y in zip(rows,rows[1:])],last_engine_sha256=last['engine_sha256'],last_observation_sha256=last['observations_sha256'],difference_count=len(findings),classifications=dict(collections.Counter(x['disposition'] for x in findings)),findings=findings,exceptions=exception,cron_restored=True,asset_policy_unchanged=True,old_events_cancelled=4,notifications=False,production_mutated=False,recurring_activation=False,writer_attribution_inferred=False,protected_acceptance=False)
    return report
if __name__=='__main__':
    try:
        result=main();print(canonical(result|dict(review_sha256=sha(canonical(result)))).decode(),flush=True)
    except Exception as e:
        print(canonical(dict(result='STOP_PE75_NATURAL_CYCLE_REVIEW',error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)).decode(),flush=True)
        raise SystemExit(1)

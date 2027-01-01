#!/usr/bin/env python3
"""Review retained native PE75 notification evidence without probes, sends or writes."""
import collections,hashlib,json,os,stat,subprocess,sys,types
from pathlib import Path

ROOT=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
V3='ca349832fc7b8bc0e77f6c15d3ed23dc61c5b62d'
V3_SHA='71347870a95c0b96adbf99abf818e65685cfbb18f46b13c5fc1e5fa5a31380b2'
RECEIPT='2157a75a86a0866746271b3bb5fb7a8bda38e1d97c058cbfa00ec4b8291b3b6e'
BEFORE='5d71d3006819c94cf7f7b6a8f189e576ac4e64c508df735368de0572a22941a6'
AFTER='8a03dda513136c0981e7029b080982640a31f12f9871a1ced93996b16ace2c03'
HA_RECEIPT='85f117f07fa1e84e7a2148ae9631a0e57efe1f7c3c8f02fd9a50a6221496e7e3'
INCIDENT='0a21fee386f59f1e39fbaebfba4f0ea152d2062b0ae62c210681fa2645b5ce41'
EVENTS={
'41829d3b52beb94075162c2e084b7f47cff6cab0e5d428e61d17d0af7763d95f':dict(kind='OUTAGE_STARTED',event_sha256='5a585cbdc96e9e01ee1e456e3858f7189b2dfa82de23b830ca30fc6eb3f93c2f'),
'687f1bd4d26589ce4a8e0b06d33a808815971a26e0cf7126709fa2e89d2c7d72':dict(kind='OUTAGE_RECOVERED',event_sha256='883d62fc1512f7ee5e79c1deeac17e2d639829177a7ddbf07722cea0133d8a1a')}
ENGINE='8a1d9e08b63d4ca721c983da02a23960b7198884deb9009a0d051918a289ae26'
class Stop(ValueError):pass
def need(ok,reason):
    if not ok:raise Stop(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def git(*args):return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=25)
def load(ref,path,digest):
    raw=git('show',ref+':'+path);need(sha(raw)==digest,'REVIEW_SOURCE_DRIFT')
    m=types.ModuleType('notification_review_'+Path(path).stem);m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,path,'exec'),m.__dict__);return m

def scope_rows(r):
    need(r['result']=='PE75_TWO_EVENTS_BROKER_ACCEPTED' and r['error'] is None and r['failure_stage'] is None and r['completed_rounds']==6 and r['incident_id']==INCIDENT and r['event_ids']==EVENTS,'RECEIPT_SCOPE')
    need(r['cron_unchanged'] is True and all(r[k] is False for k in ('automatic_retry','recurring_activation','recipient_delivery_proven')) and r['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED','RECEIPT_AUTHORITY')
    rows=r['rounds'];need(len(rows)==6,'ROUND_COUNT')
    samples=set()
    start,recover=EVENTS
    for i,(row,state,event) in enumerate(zip(rows,['AVAILABLE','DEGRADED','DEGRADED','OFFLINE','RECOVERING','AVAILABLE'],[None,None,None,start,None,recover]),1):
        need(row['round']==i and row['states']==[state,'NOT_MONITORED'] and row['event_id']==event and row['event_kind']==(EVENTS[event]['kind'] if event else None) and row['outcomes']==({event:'TRANSPORT_ACCEPTED'} if event else {}),'ROUND_SCOPE')
        need(len(row['sample_ids'])==2 and len(set(row['sample_ids']))==2 and not samples.intersection(row['sample_ids']),'SAMPLE_REUSE')
        samples.update(row['sample_ids'])
    need(len(samples)==12 and rows[-1]['engine_sha256']==ENGINE,'FINAL_ROUND_SCOPE')
    return rows

def review_capture(q,n,p,ev,control,r,count):
    n.CONTROL=control
    a=n.retained_capture(q.read,'before',r['before_capture_sha256'],ev)
    b=n.retained_capture(q.read,'after',r['after_capture_sha256'],ev)
    diff=p.compare(ev,a,b,None)
    for row in diff:row['allowed']=False
    need(len(diff)==count and canonical(diff)==canonical(r['differences']),'CAPTURE_DIFFERENCE_DRIFT')
    keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
    findings=[n.classify(keys[x['object_sha256']],a._objects.get(keys[x['object_sha256']]),b._objects.get(keys[x['object_sha256']]),ev) for x in diff]
    return dict(difference_count=count,classifications=dict(collections.Counter(x['disposition'] for x in findings)),findings=findings,exceptions=[x for x in findings if x['disposition'] in ('UNADJUDICATED_EXCEPTION','UNEXPECTED_PROTECTED_CHANGE')])

def main():
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_BASELINE')
    v=load(V3,'tools/pe75_notification_session_v3.py',V3_SHA)
    q=v.source_module(v.QREF,'tools/pe75_recurring_qualification.py',v.QSHA)
    p=q.load(BASE,'tools/pe74_bounded_prepare.py','b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff')
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    n=q.load('7703b6ef621493b131b2bdbf6ef371589ca5a72d','tools/pe75_natural_cycle_review.py','a5e96e942aa2b2873e781246d597d5c63e5f138e0047b3b1270fd1138a39ef90')
    f=q.load(BASE,'tools/hioc-pe73-pi3-delivery.py','76b422edc73ed87baba94fef6fcfa8e197a564d4d8f57c95dba6b8a1624907d2')
    fs=f.NativeFS(ROOT)
    q.CONTROL=v.CONTROL;q.directory()
    raw=q.read(v.CONTROL/'receipt.json');r=json.loads(raw)
    need(sha(raw)==RECEIPT and canonical(r)==raw and r['before_capture_sha256']==BEFORE and r['after_capture_sha256']==AFTER and r['prior_failed_receipt_sha256']==v.PRIOR_PI3,'RECEIPT_DIGEST')
    rows=scope_rows(r)
    for i,row in enumerate(rows,1):
        need(q.read(v.CONTROL/f'round-{i}.reserved')==b'reserved' and q.read(v.CONTROL/f'round-{i}.json')==canonical(row),'ROUND_RETAINED_DRIFT')
    need(not os.path.lexists(v.CONTROL/'round-7.reserved'),'EXTRA_ROUND')
    previous,prior_intent,reserved,_=v.prior_evidence(q,p,ev)
    need(not reserved and r['incident_id']==prior_intent['incident_id'],'PRIOR_SCOPE')
    pre=q.read(v.CONTROL/'engine.before')
    need(sha(pre)==v.ENGINE and json.loads(pre)==previous,'ENGINE_PREIMAGE_DRIFT')
    intent=q.obj(v.CONTROL/'intent.json')
    need(intent['receipt_sha256']==v.RECEIPT and intent['prior_failed_receipt_sha256']==v.PRIOR_PI3 and intent['incident_id']==INCIDENT and intent['prior_stage']=='LOCK_BEFORE_FIRST_RESERVATION' and intent['maximum_rounds']==6 and intent['maximum_requests']==36 and intent['scheduler_changes'] is False,'INTENT_SCOPE')
    sys.path.insert(0,str(ROOT/'pi4/lib'))
    from hioc.availability_incidents import validate_state
    from hioc.availability_contract import strict_json
    path=ROOT/'state/incidents/pe7.json'
    raw=q.read(path);need(sha(raw)==ENGINE,'CURRENT_ENGINE_DRIFT')
    current=validate_state(strict_json(raw,limit=16777216,depth=24))
    old=previous['outbox'];new=current['outbox']
    need(len(old)==4 and all(x['state']=='CANCELLED' and x['grant'] is None and new.get(k)==x for k,x in old.items()) and set(new)==set(old)|set(EVENTS),'OUTBOX_SCOPE')
    for eid,x in EVENTS.items():
        item=new[eid];event=item['event']
        need(item['state']=='TRANSPORT_ACCEPTED' and item['grant']['state']=='TRANSPORT_ACCEPTED' and event['incident_id']==INCIDENT and event['event_kind']==x['kind'] and sha(canonical(event))==x['event_sha256'],'EVENT_DRIFT')
    cases=[x for x in current['cases'].values() if x['incident_id']==INCIDENT]
    need(len(cases)==1 and cases[0]['lifecycle']=='resolved','CASE_NOT_RESOLVED')
    record_raw=fs.read('backups/pe75-recurring-delivery-v1/journal.json');need(sha(record_raw)==q.JOURNAL_SHA,'DELIVERY_DRIFT');record=json.loads(record_raw)
    def disabled():
        need(sha(q.cron())==q.CRON_SHA and q.cron()==q.read(v.OLD/'cron.before') and not os.path.lexists(q.CONFIG) and not os.path.lexists(v.OLD/'activation.json') and q.port_clear(),'DISABLED_SCOPE_DRIFT')
        need(sha(q.read(ROOT/'state/inventory/assets.json'))==v.ASSETS and sha(q.read(path))==ENGINE,'STATE_DRIFT')
        for group in (record['installed'],record['protected']['dependencies']):
            need({k:fs.snapshot(k) for k in group}==group,'RUNTIME_DEPENDENCY_DRIFT')
    disabled()
    prior=review_capture(q,n,p,ev,v.PRIOR_CONTROL,q.obj(v.PRIOR_CONTROL/'receipt.json'),12)
    final=review_capture(q,n,p,ev,v.CONTROL,r,24)
    disabled()
    return dict(result='PE75_NOTIFICATION_RETAINED_REVIEW',receipt_sha256=RECEIPT,pi5_owner_supplied_receipt_sha256=HA_RECEIPT,verified_rounds=6,distinct_samples=12,old_events_cancelled=4,new_transport_events=EVENTS,incident_resolved=True,asset_policy_unchanged=True,cron_restored=True,prior_protection=prior,notification_protection=final,recipient_delivery_original='FAILED_OWNER_REPORTED',direct_diagnostic_delivery='D_RECEIVED_OWNER_REPORTED',protected_acceptance=False,recurring_activation=False,production_mutated=False,writer_attribution_inferred=False)
if __name__=='__main__':
    try:
        report=main();print(canonical(report|dict(review_sha256=sha(canonical(report)))).decode(),flush=True)
    except Exception as exc:
        print(canonical(dict(result='STOP_PE75_NOTIFICATION_EVIDENCE_REVIEW',error=str(exc) if isinstance(exc,Stop) else type(exc).__name__,production_mutated=False,recurring_activation=False)).decode(),flush=True)
        raise SystemExit(1)

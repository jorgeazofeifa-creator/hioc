#!/usr/bin/env python3
"""Read-only reconciliation of retained finite sessions; never rerun a transition."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
V5='046d2f7cf347d212733f9895fec9f29330556506'
V5_SHA='acb41437fb64408f101076fbd920905f87bd65a4010258457fd1788c221a4337'
RECEIPT='da3b392f53b265ae6d2600416a2e33f9e8fa190791e3ad296b6ed6f5eea009e1'
STORE='cd86a9376013de6309cbc4c1c52c1d67bb4a1df0bb14aa239cd92e34c4c94155'
ENGINE='c7e0a506cc9d3946422ce02fcde36a911201238db023f3e809eec5b1ed4c5eb3'
OBS='82ec9109e309637cd8bf07eea0c0d753e598d1c64786043fc1a4ae6d11747cee'
STAGE='ENTRY'
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def module():
    path='tools/pe74_policy_transition_session_v5.py'
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',V5+':'+path],cwd=SOURCE,timeout=20)
    need(sha(raw)==V5_SHA,'TRANSITION_RUNNER_DRIFT')
    m=types.ModuleType('pe74_reviewed_transitions');m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def verify_final_receipt(value,partial,events):
    need(value['result']=='BOUNDED_TRANSITIONS_VERIFIED' and value['error'] is None
         and value['completed_steps']==10 and len(value['steps'])==10 and value['steps'][:6]==partial['steps']
         and value['store_revision']==13 and value['store_sha256']==STORE
         and value['engine_sha256']==ENGINE and value['observation_sha256']==OBS
         and value['source_rounds']==1 and value['retained_source_rounds']==2
         and value['test_outbox']==[dict(event_id=k,grant_present=False,state='CANCELLED') for k in sorted(events)]
         and all(value[k] is False for k in ('listener_active','notifications_dispatched','recurring_activation','automatic_retry'))
         and value['test_outbox_retired'] is True and value['historical_p_gap_preserved'] is True
         and value['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED','FINAL_RECEIPT_SCOPE')
    need([s['store_revision'] for s in value['steps']]==list(range(4,14))
         and [s['step'] for s in value['steps']]==list(range(1,11))
         and [s['states'] for s in value['steps']]==[[x,'NOT_MONITORED'] for x in
            ['NOT_MONITORED']*7+['STALE','NOT_MONITORED','AVAILABLE']]
         and all(s['test_events_cancelled'] is True for s in value['steps'])
         and value['steps'][7]['fresh_source_at_evaluation'] is False
         and value['steps'][9]['fresh_source_at_evaluation'] is True
         and value['steps'][9]['engine_sha256']==ENGINE,'FINAL_STEP_STATES')

def main():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    m=module();q=m.git_module('pe74_recovery',m.RECOVERY_RELEASE,'tools/pe74_source_recovery_session.py',m.RECOVERY_RUNNER_SHA)
    check=m.git_module('pe74_source_review',m.REVIEW_RELEASE,'tools/pe74_source_evidence_review.py',m.REVIEW_RUNNER_SHA)
    r=q.reviewer();v=r.module()
    review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
    cont=review.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.availability_contract import digest,strict_json,timestamp
    from hioc.availability_incidents import validate_state
    from hioc.availability_local_source import TARGET,PEER,validate_batch
    STAGE='RUNTIME_AND_RECEIPTS'
    _,controller,record=cont.delivery_identity(p,t)
    _,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    for n,expected in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,n))==expected,'PREPARED_CONFIGURATION_DRIFT')
    profiles=t.profile_assessment();need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    refs={digest(k):k for k in profiles};need(set(refs)=={TARGET,PEER},'COHORT_DRIFT')
    ids=[refs[TARGET],refs[PEER]];cohort=dict(target=ids[0],peer=ids[1])
    store=PolicyStore(p.HOME);service=PolicyService(store);current=store.load_store()
    engine=p.HOME/p.ENGINE;obs=p.HOME/p.OBS/'observations.json'
    need(sha(store.read_bytes(store.store_path))==STORE and store.durability_pair_confirmed(current)
         and all(service.attachment(k)=='strong' for k in ids),'FINAL_POLICY_DRIFT')
    def saved(prefix,expected):
        raw=p.read_capture(t,evidence,prefix+'receipt');value=json.loads(raw)
        need(sha(raw)==expected and canonical(value)==raw,'RETAINED_RECEIPT_DRIFT')
        return value
    old=saved(q.V3_PREFIX,q.V3_RECEIPT);recovery=saved(q.PREFIX,check.RECOVERY)
    rounds,events=check.success_chain(q,q.validate_retained(old,r.FINAL_STORE),recovery,r.FINAL_STORE)
    event_ids=[x['event_id'] for x in events]
    partial=saved(m.PARTIAL_PREFIX,m.PARTIAL_RECEIPT);m.verify_partial_stop(partial,event_ids)
    final=saved(m.PREFIX,RECEIPT);verify_final_receipt(final,partial,event_ids)
    need(final['prior_partial_receipt_sha256']==m.PARTIAL_RECEIPT and final['prior_idle_stop_sha256']==m.PRIOR_STOP_SHA
         and final['second_idle_stop_sha256']==m.SECOND_STOP_SHA,'RECEIPT_PREDECESSOR_DRIFT')
    first=saved(m.PRIOR_PREFIX,m.PRIOR_STOP_SHA);m.verify_idle_stop(first,r.FINAL_STORE,check.ENGINE,check.OBSERVATIONS,event_ids)
    second=saved(m.SECOND_PREFIX,m.SECOND_STOP_SHA);m.verify_baseline_stop(second,r.FINAL_STORE,event_ids)
    cfg=json.loads(t.read(files,'backend.bounded.json'));trust=cfg['issuer_trusts'][0];actor=next(iter(trust['actors']))
    need(len(cfg['issuer_trusts'])==len(trust['actors'])==1 and trust['enabled'] is True
         and all(set(x)==set(ids) for x in trust['actors'][actor].values()),'TRUST_SCOPE')
    migration=json.loads(t.read(evidence,'continuation-receipt.json'))['migration'];backup=store.backup_dir/migration['backup_name']
    STAGE='RETAINED_PROTECTION'
    reports=[];backups_by_prefix={}
    for prefix,value,count,nominated in ((m.PRIOR_PREFIX,first,10,0),(m.SECOND_PREFIX,second,19,7),
            (m.PARTIAL_PREFIX,partial,31,19),(m.PREFIX,final,22,15)):
        need(review.ns(value['before']['started_at'])<=review.ns(value['before']['ended_at'])
            <=review.ns(value['after']['started_at'])<=review.ns(value['after']['ended_at']),'CAPTURE_ORDER')
        a,b=(r.capture(p,t,ev,evidence,prefix+label,value[label]) for label in ('before','after'))
        backups=r.new_backups(p,store,a,b);backups_by_prefix[prefix]=backups
        for path in backups:
            need(r.fingerprint(path)==b._objects[('historical_journals',str(path))].fp,'BACKUP_METADATA_DRIFT')
        keys={sha(canonical(k)):k for k in set(a._objects)|set(b._objects)}
        owned={('producer_state',str(p.HOME/x)) for x in (p.STORE,p.STATUS,p.MARKER,'state/inventory',p.ENGINE,p.OBS,'state/incidents',p.OBS+'/observations.json')}
        owned|={('historical_journals',str(f)) for f in backups|{store.backup_dir}}
        owned|={('locks',x) for x in (p.ASSET_LOCK,p.INCIDENT_LOCK,'/tmp/hioc-pe7-observations.lock')}
        if prefix==m.PRIOR_PREFIX:owned=set()
        diffs=p.compare(ev,a,b,backup);findings=[]
        for row in diffs:
            key=keys[row['object_sha256']];row.update(allowed=False,session_candidate=key in owned)
            old_obj=a._objects.get(key);new_obj=b._objects.get(key)
            artifact,_,writer,_=ev._authority(key,'UNRESOLVED_'+row['object_sha256'][:12])
            safe=r.safe_metadata(old_obj,new_obj,key in owned)
            if safe and key in owned:
                lo=review.ns(value['before']['started_at']);hi=review.ns(value['after']['ended_at'])
                safe=all(lo<=new_obj.fp[j]<=hi for j in (7,8) if old_obj is None or old_obj.fp is None or old_obj.fp[j]!=new_obj.fp[j])
            disposition=('SCOPED_CANDIDATE_METADATA_CORROBORATED' if safe else 'SCOPED_CANDIDATE_REVIEW_REQUIRED') if key in owned else 'UNADJUDICATED_REVIEW_REQUIRED'
            findings.append(dict(object_sha256=row['object_sha256'],category=key[0],artifact=artifact,declared_writer=writer,disposition=disposition))
        need(canonical(diffs)==canonical(value['differences']) and len(diffs)==count
            and sum(x['session_candidate'] for x in diffs)==nominated,'RETAINED_DIFFERENCE_DRIFT')
        reports.append(dict(session=prefix,difference_count=count,findings=findings))
    STAGE='TEN_NATIVE_COMMITS'
    later=backups_by_prefix[m.PREFIX];need(len(later)==3,'FINAL_BACKUP_COUNT')
    chain={}
    for f in later:
        val,raw=store.load_backup(f.name);rev=val['store_revision'];need(rev not in chain,'BACKUP_DUPLICATE')
        chain[rev]=(val,sha(raw),f)
    need(set(chain)=={10,11,12} and chain[10][1]==m.PARTIAL_STORE,'FINAL_BACKUP_CHAIN')
    chain[13]=(current,STORE,None)
    verified=m.verify_partial_chain(store,t,evidence,chain[10][0],backups_by_prefix[m.PARTIAL_PREFIX],partial,cohort,digest(trust['issuer']),digest(actor))
    for n in range(7,11):
        role,fields,label,_=m.TRANSITIONS[n-1];key=cohort[role]
        if n==7:entry=verified[6]
        else:
            prior,prior_sha,f=chain[n+2];after=chain[n+3][0]
            gate=dict(asset_id=key,store_epoch=prior['store_epoch'],expected_store_revision=prior['store_revision'],expected_revision=prior['assets'][key]['revision'],fields=fields)
            need(t.read(evidence,m.PREFIX+f'step-{n+2}.json')==canonical(gate),'FINAL_GATE_DRIFT')
            entry=m.verified_transition(store,prior,after,gate,{f},digest(trust['issuer']),digest(actor),prior_sha)
        row=final['steps'][n-1]
        need(t.read(evidence,m.PREFIX+f'result-{n}.json')==canonical(row) and row['test']==label
             and all(row[k]==val for k,val in entry.items()),'FINAL_RESULT_DRIFT')
    STAGE='FINAL_NATIVE_STATE'
    need(sha(store.read_bytes(engine))==ENGINE and sha(store.read_bytes(obs))==OBS,'ENGINE_OR_SOURCE_DRIFT')
    state=validate_state(strict_json(store.read_bytes(engine),limit=16777216,depth=24))
    rows=strict_json(store.read_bytes(obs),limit=262144,depth=6)['observations'];validate_batch(rows)
    case_key=digest(['pe7_expected_availability',ids[0]])
    need(set(state['cases'])=={case_key} and set(state['evaluations'])==set(ids) and state['legacy_active'] is None,'FINAL_CASE_SCOPE')
    case=state['cases'][case_key]
    need(case['incident_id']==q.INCIDENT and case['episode']==1 and case['lifecycle']=='resolved'
         and case['resolved_at']==rounds[-1]['evaluated_at'] and set(state['outbox'])==set(event_ids)
         and all(x['state']=='CANCELLED' and x['grant'] is None for x in state['outbox'].values()),'FINAL_CASE_OUTBOX_DRIFT')
    need([current['assets'][k]['revision'] for k in ids]==[5,7]
         and [state['evaluations'][k]['policy_revision'] for k in ids]==[5,7]
         and [state['evaluations'][k]['evaluation']['availability_state'] for k in ids]==['AVAILABLE','NOT_MONITORED']
         and all(x['evidence_kind']=='POSITIVE' for x in rows),'FINAL_POLICY_APPLICATION_DRIFT')
    evaluated=timestamp(state['evaluations'][ids[0]]['evaluation']['evaluated_at'])
    need(all(timestamp(x['observed_at'])<=evaluated<timestamp(x['valid_until']) for x in rows),'FINAL_FRESHNESS_AT_EVALUATION_DRIFT')
    need(not os.path.lexists(p.HOME/'config/pe7_availability.json')
         and not subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=10).strip(),'ACTIVATION_UNEXPECTED')
    for pattern in ('[h]ioc-submit-targeted-network.py','[h]ioc-availability-adapter.py'):
        proc=subprocess.run(['/usr/bin/pgrep','-f',pattern],capture_output=True,timeout=10)
        need(proc.returncode==1 and not proc.stdout,'SOURCE_OR_ADAPTER_ACTIVE')
    need(controller.observe()==record['before']['scheduler'],'SCHEDULER_DRIFT')
    need(sha(store.read_bytes(store.store_path))==STORE and sha(store.read_bytes(engine))==ENGINE
         and sha(store.read_bytes(obs))==OBS,'FINAL_READBACK_DRIFT')
    findings=[f for session in reports for f in session['findings']]
    return dict(result='TEN_TRANSITIONS_NATIVE_READ_ONLY_REVIEW_PASS',verified_transitions=10,store_revision=13,
        store_sha256=STORE,receipt_sha256=RECEIPT,engine_sha256=ENGINE,observation_sha256=OBS,
        evaluated_revisions=[5,7],last_evaluated_states=['AVAILABLE','NOT_MONITORED'],test_outbox_retired=True,
        incident_lifecycle='resolved',session_reviews=reports,
        scoped_candidate_metadata_corroborated=sum(f['disposition']=='SCOPED_CANDIDATE_METADATA_CORROBORATED' for f in findings),
        unadjudicated_count=sum(f['disposition']!='SCOPED_CANDIDATE_METADATA_CORROBORATED' for f in findings),
        historical_migration_p_gap_preserved=True,protected_acceptance=False,pe74_acceptance=False,
        production_mutated=False,observation_submitted=False,evaluation_run=False,recurring_activation=False)

if __name__=='__main__':
    try:result=main()
    except Exception as e:result=dict(result='STOP_TRANSITION_READ_ONLY_REVIEW',stage=STAGE,error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)
    print(canonical(result).decode(),flush=True)

#!/usr/bin/env python3
"""One read-only review of the retained PE74 operator sessions and native store.
No capture rerun, migration, Asset edit, source probe, listener, or HA access.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import types
import subprocess

SOURCE=Path('/home/jazofv1/hioc-release-source')
SESSION_RELEASE='19b2e72b21fd0bbba34a27494e37a93a6ac0b5a1'
SESSION_SHA='38e496f27fa500116f2958433b38c743398ad7712bd91d1a3524e96e12102017'
SESSIONS={
 'v1':('7c9fd4411a88d23934f2c83a59703aa8d9cc44a6e2d7cf77d6fd00cda27637f7',21,1),
 'v2':('263fbeab868faf92fad4b2f7eda68689f3446e9c15fadd81fc5bf3e9ea90ce0e',9,0),
 'v3':('4409955990324edffdad59beec9bb776d3ab7a31450365d52f12ea18d7d9a895',18,7)}
FINAL_STORE='ae6d4cd2005941fe6fee80544841d6dc8ecbd9f707a5c54a2a347e56aa12cdcc'
CREATIONS=[
 dict(asset_ref='7ff417d97761bf022d39772bdf6fa61e65665acc560cf5787dec1651d73194e9',receipt_sha256='0015ebfc041083c5552fed2e73d6cef8e64dbd49ee855cac3d940601b6da98a0',revision=1,store_revision=2,expected_availability=True),
 dict(asset_ref='204d2173f0536afb0c6606e3a967dcad81ac98584e783cf612aee7e6c8b4fb49',receipt_sha256='834e4703185a0fc64b1b37bc2d57089fa3480939244c41bc2bb10dce12e312fb',revision=1,store_revision=3,expected_availability=False)]
STAGE='ENTRY'
class Stop(ValueError):pass
def need(ok,code):
    if not ok:raise Stop(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def module():
    path='tools/pe74_operator_session_v3.py'
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',SESSION_RELEASE+':'+path],cwd=SOURCE,timeout=20)
    need(sha(raw)==SESSION_SHA,'SESSION_SOURCE_DRIFT')
    m=types.ModuleType('pe74_completed_session');m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def capture(p,t,ev,evidence,prefix,ref):
    raw=p.read_capture(t,evidence,prefix);value=json.loads(raw)
    need(sha(raw)==ref['sha256'] and canonical(value)==raw,'SESSION_CAPTURE_DRIFT')
    objects=ev._flatten(value)
    need(ev._pe5_endpoint_observation(objects)['security_status']=='PASS','SESSION_ENDPOINT_SECURITY')
    return types.SimpleNamespace(_objects=objects)
def new_backups(p,store,a,b):
    from hioc.assets import BACKUP_RE
    keys=set(b._objects)-set(a._objects)
    directory=store.backup_dir
    return {Path(k[1]) for k in keys if k[0]=='historical_journals' and Path(k[1]).parent==directory
            and BACKUP_RE.fullmatch(Path(k[1]).name)}
def fingerprint(path):
    s=path.lstat()
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def safe_metadata(a,b,owned=False):
    """Metadata compatibility only; never proof of the identity of the writer."""
    fa=a.fp if a else None;fb=b.fp if b else None
    if not fb:return False
    directory=stat.S_ISDIR(fb[2])
    if not (directory or stat.S_ISREG(fb[2])) or (fb[3:5]!=(1000,1000) and (owned or not fa or fa[3:5]!=fb[3:5] or fb[3:5]!=(0,0))):return False
    if stat.S_IMODE(fb[2])&0o022 or (not directory and fb[5]!=1):return False
    if owned and not directory and stat.S_IMODE(fb[2])!=0o600:return False
    if fa is None:return not directory or not owned
    if fa[0]!=fb[0] or fa[2:5]!=fb[2:5]:return False
    return not directory or fa[:5]==fb[:5]
def review_session(p,t,ev,review,store,evidence,backup,version,expected):
    sha_expected,count,nominated=expected
    prefix='operator-session-'+version+'-'
    raw=p.read_capture(t,evidence,prefix+'receipt');r=json.loads(raw)
    need(sha(raw)==sha_expected and canonical(r)==raw,'SESSION_RECEIPT_DRIFT')
    need(r['listener_active'] is False and r['listener_ready'] is True and r['recurring_activation'] is False
         and r['error'] is None and r['verification_error'] is None and r['historical_p_gap_preserved'] is True
         and r['protection_disposition']=='INDEPENDENT_REVIEW_REQUIRED','SESSION_RECEIPT_SCOPE')
    if version!='v3':
        need(r['result']=='BOUNDED_CREATION_INCOMPLETE' and r['asset_count']==0 and r['store_revision']==1
            and r['creation_receipts']==[],'PRIOR_CREATION_DRIFT')
    else:
        need(r['result']=='TWO_EXPLICIT_HA_CREATIONS_VERIFIED' and r['asset_count']==2 and r['store_revision']==3
            and r['store_sha256']==FINAL_STORE and r['creation_receipts']==CREATIONS and r['stop_reason']=='DONE','FINAL_CREATION_DRIFT')
    need(review.ns(r['before']['started_at'])<=review.ns(r['before']['ended_at'])<=review.ns(r['after']['started_at'])<=review.ns(r['after']['ended_at']),'CAPTURE_ORDER')
    a,b=(capture(p,t,ev,evidence,prefix+label,r[label]) for label in ('before','after'))
    backups=new_backups(p,store,a,b)
    need(len(backups)==(2 if version=='v3' else 0),'SESSION_BACKUP_SET')
    paths={sha(canonical(key)):key for key in set(a._objects)|set(b._objects)}
    owned={('producer_state',str(p.HOME/n)) for n in (p.STORE,p.STATUS,p.MARKER,'state/inventory')}
    owned|={('historical_journals',str(path)) for path in backups}
    owned.add(('historical_journals',str(store.backup_dir)))
    diff=p.compare(ev,a,b,backup)
    for row in diff:
        row['allowed']=False;row['session_candidate']=paths[row['object_sha256']] in owned
    need(canonical(diff)==canonical(r['differences']) and len(diff)==count
         and sum(row['session_candidate'] for row in diff)==nominated,'SESSION_DIFFERENCE_DRIFT')
    if version=='v3':
        need({paths[row['object_sha256']] for row in diff if row['session_candidate']}==owned,'CREATION_CHANGE_SET')
    findings=[]
    for row in diff:
        key=paths[row['object_sha256']];old=a._objects.get(key);new=b._objects.get(key)
        name,_,writer,_=ev._authority(key,'UNRESOLVED_'+row['object_sha256'][:12])
        # Fixed known legacy paths are safe labels, not inferred writer identity.
        known={**dict(zip(review.IDS,review.NAMES)),**review.LEGACY}
        name=known.get(row['object_sha256'],name)
        own=version=='v3' and key in owned
        if own:
            need(safe_metadata(old,new,True),'CREATION_METADATA_UNSAFE')
            need(review.ns(r['before']['started_at'])<=new.fp[7]<=review.ns(r['after']['ended_at'])
                and review.ns(r['before']['started_at'])<=new.fp[8]<=review.ns(r['after']['ended_at']),'CREATION_CHANGE_TIME')
        safe=safe_metadata(old,new)
        disposition='BOUND_CREATION_CANDIDATE' if own else 'UNADJUDICATED_METADATA_COMPATIBLE' if key[0] in ('producer_state','locks') and safe else 'UNADJUDICATED_REVIEW_REQUIRED'
        findings.append(dict(category=key[0],object_sha256=row['object_sha256'],artifact=name,declared_writer=writer,
            disposition=disposition))
    return r,a,b,backups,findings

def main():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    STAGE='BOUND_RETAINED_RUNTIME_TRUST'
    v=module()
    review=v.git_module('pe74_prior_review',v.REVIEW_COMMIT,'tools/pe74_preparation_review.py',v.REVIEW_SHA)
    cont=review.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    _,controller,record=cont.delivery_identity(p,t)
    _,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000));evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    for n,digest in {**p.TRUST_HASHES,**review.CONFIGS}.items():need(sha(t.read(files,n))==digest,'PREPARED_CONFIGURATION_DRIFT')
    profiles=t.profile_assessment()
    need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    from hioc.asset_policy import PolicyStore,PolicyService
    from hioc.availability_contract import digest
    from hioc.availability_local_source import TARGET,PEER
    store=PolicyStore(p.HOME);service=PolicyService(store)
    need(all(service.attachment(k)=='strong' for k in profiles),'COHORT_ATTACHMENT_DRIFT')
    need({digest(k) for k in profiles}=={TARGET,PEER},'COHORT_SCOPE')
    need(not os.path.lexists(p.HOME/'config/pe7_availability.json'),'OPERATIVE_CONFIG_UNEXPECTED')
    need(sha(store.read_bytes(p.HOME/p.ENGINE))==review.ENGINE and not any((p.HOME/p.OBS).iterdir()),'ENGINE_OR_OBSERVATIONS_CHANGED')
    STAGE='RETAINED_MIGRATION_AND_SESSION_REVIEW'
    raw=t.read(evidence,'continuation-receipt.json');need(sha(raw)==review.RECEIPT,'CONTINUATION_RECEIPT_DRIFT')
    migration=json.loads(raw)['migration']
    original=store.backup_dir/migration['backup_name']
    value,raw=store.load_backup(original.name)
    need(value['schema_version']=='1.0' and value['asset_count']==0 and sha(raw)==migration['backup_sha256']==migration['prior_sha256'],'MIGRATION_BACKUP_DRIFT')
    reports={}
    final=None
    for version,expected in SESSIONS.items():
        r,a,b,backups,findings=review_session(p,t,ev,review,store,evidence,original,version,expected)
        reports[version]=dict(receipt_sha256=expected[0],difference_count=expected[1],findings=findings)
        if version=='v3':final=(r,a,b,backups)
    STAGE='NATIVE_CREATION_CHAIN_READBACK'
    r,a,b,backups=final
    prior_candidates=[]
    for path in backups:
        value,raw=store.load_backup(path.name)
        need(fingerprint(path)==b._objects[('historical_journals',str(path))].fp,'CREATION_BACKUP_METADATA_DRIFT')
        if sha(raw)==v.INITIAL_STORE_SHA:prior_candidates.append(value)
    need(len(prior_candidates)==1,'PRIOR_SCHEMA2_BACKUP_DRIFT')
    prior=prior_candidates[0];current=store.load_store()
    need(sha(store.read_bytes(store.store_path))==FINAL_STORE and store.durability_pair_confirmed(current),'LIVE_STORE_NOT_CONFIRMED')
    cfg=v.narrowed(json.loads(t.read(files,'backend.bounded.json')));trust=cfg['issuer_trusts'][0];actor=next(iter(trust['actors']))
    ids={digest(k):k for k in trust['actors'][actor]['get']}
    need(set(ids)=={TARGET,PEER},'LIVE_ACL_SCOPE')
    receipts=v.check_created(store,prior,current,backups,{ids[TARGET]:True,ids[PEER]:False},digest(trust['issuer']),digest(actor))
    need(receipts==CREATIONS,'CREATION_CHAIN_DRIFT')
    for name in (p.STORE,p.STATUS,p.MARKER):
        path=p.HOME/name
        need(fingerprint(path)==b._objects[('producer_state',str(path))].fp,'CREATION_FILE_METADATA_DRIFT')
    need(store.durability_pair_confirmed(current) and sha(store.read_bytes(store.store_path))==FINAL_STORE,'FINAL_STORE_DRIFT')
    need(controller.observe()==record['before']['scheduler'],'SCHEDULER_DRIFT')
    return dict(result='OPERATOR_CREATIONS_AND_PROTECTION_REVIEWED',asset_count=2,store_revision=3,store_sha256=FINAL_STORE,
        verified_creation_receipts=receipts,session_reviews=reports,original_migration_capture='INSUFFICIENT_EVIDENCE_PRESERVED',
        creation_candidates_verified=7,unadjudicated_count=sum(x['disposition']!='BOUND_CREATION_CANDIDATE' for v in reports.values() for x in v['findings']),
        protected_acceptance=False,production_mutated=False,listener_started=False,observation_submitted=False,
        evaluation_run=False,recurring_activation=False)
if __name__=='__main__':
    try:result=main()
    except Exception as e:
        result=dict(result='STOP_READ_ONLY_OPERATOR_EVIDENCE_REVIEW',stage=STAGE,error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)
    print(canonical(result).decode(),flush=True)

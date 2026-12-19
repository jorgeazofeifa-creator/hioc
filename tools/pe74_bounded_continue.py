#!/usr/bin/env python3
"""Narrow recovery after the native PE74 engine lock timeout.

Read-only reconciliation, one bounded acquisition of the existing incident lock,
then initialize the as-yet absent engine and stage finite configs. Never invoke
migration, rotate epoch, remove a lock, terminate a holder, or retry automatically.
The original interrupted protected capture stays immutable and is not a PASS.
"""
import argparse
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

PARENT='ca381d08b6b8147daed0611a965e76933c88bb7b'
RUNNER='tools/pe74_bounded_prepare.py'
RUNNER_SHA='b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff'
SOURCE=Path('/home/jazofv1/hioc-release-source')
AUTH='PE74_CONTINUE_AFTER_INCIDENT_LOCK_TIMEOUT_APPROVED'
WAIT_SECONDS=120
STAGE='ENTRY'


class Stop(ValueError):pass


def need(value,code):
    if not value:raise Stop(code)


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def sha(raw):return hashlib.sha256(raw).hexdigest()


def previous():
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',PARENT+':'+RUNNER],cwd=SOURCE,timeout=20)
    need(sha(raw)==RUNNER_SHA,'ORIGINAL_RUNNER_IDENTITY')
    m=types.ModuleType('pe74_interrupted_preparation');m.__file__=str(SOURCE/RUNNER)
    sys.modules[m.__name__]=m;exec(compile(raw,m.__file__,'exec'),m.__dict__);return m


def lock_report(path):
    # Diagnostic only: do not acquire, unlink, truncate, signal, or disclose args.
    try:
        s=Path(path).lstat()
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'LOCK_IDENTITY_UNSAFE')
        dev=(os.major(s.st_dev),os.minor(s.st_dev),s.st_ino)
        raw=Path('/proc/locks').read_bytes();need(len(raw)<=1048576,'LOCK_REPORT_LIMIT')
        holders=[]
        for line in raw.decode('ascii').splitlines():
            fields=line.split()
            if len(fields)<6 or fields[1]=='->':continue
            try:
                a,b,c=fields[5].split(':')
                if (int(a,16),int(b,16),int(c))!=dev:continue
                pid=int(fields[4]);kind='OTHER_OR_UNREADABLE'
                if pid>0:
                    try:
                        args=(Path('/proc')/str(pid)/'cmdline').read_bytes().split(b'\0')
                        if any(b'hioc-incident-engine-v2.py' in arg for arg in args):
                            kind='EXISTING_INCIDENT_ENGINE_INVOCATION'
                        elif any(arg.endswith(b'/flock') or arg==b'flock' for arg in args):
                            kind='FLOCK_PROCESS'
                    except OSError:pass
                holders.append({'lock_type':fields[1],'access':fields[3],'holder_kind':kind,'pid':pid})
            except (ValueError,IndexError):continue
        return dict(observation='PROC_LOCKS_OBSERVED',mode=oct(stat.S_IMODE(s.st_mode)),holders=holders)
    except Exception:
        return dict(observation='UNAVAILABLE',holders=[])


def delivery_identity(p,t):
    d=p.source_module(t.DELIVERY,'tools/pe74_source_delivery.py',t.DELIVERY_SHA)
    primitive,payload=d.source_gate();controller=d.Delivery(primitive.NativeFS(p.HOME),payload)
    record=controller.load();r=controller.receipt(record)
    need(r['journal_sha256']==t.JOURNAL and r['result']=='DELIVERED_DISABLED' and
        r['installed']==7 and r['restored']==0 and r['pending'] is False,'DELIVERY_JOURNAL_DRIFT')
    need(controller.snapshot()=={**record['before']['runtime'],**record['installed']} and
        controller.dependency_snapshot()==record['before']['dependencies'] and
        controller.observe()==record['before']['scheduler'],'RUNTIME_OR_SCHEDULER_DRIFT')
    return d,controller,record


def migration_proof(p,t,evidence,store,original,record):
    """Verify exact original v1 bytes and one completed, durable v2 migration."""
    from hioc.asset_policy import validate_versioned
    prior_bytes=t.read(evidence,'asset-before.json')
    prior=validate_versioned(json.loads(prior_bytes))
    need(prior['schema_version']=='1.0' and prior['assets']=={} and prior['asset_count']==0,'ORIGINAL_ASSET_SCOPE')
    protected=record['before']['protected']
    need(protected[p.STORE]['sha256']==sha(prior_bytes),'PRE_MIGRATION_BYTES_DRIFT')
    for path,name in ((p.STATUS,'status-before.json'),(p.MARKER,'marker-before.json')):
        old=protected[path]
        if old['exists']:need(sha(t.read(evidence,name))==old['sha256'],'PRE_MIGRATION_COMPANION_DRIFT')
        else:need(not os.path.lexists(p.EVIDENCE/name),'UNEXPECTED_PRE_MIGRATION_COMPANION')
    current=store.load_store()
    need(current['schema_version']=='2.0' and current['store_revision']==1 and current['assets']=={} and
        current['asset_count']==0 and current['policy_requests']==[],'MIGRATED_STORE_SCOPE')
    expected=copy.deepcopy(prior)
    expected.update(schema_version='2.0',store_epoch=current['store_epoch'],store_revision=1,policy_requests=[])
    need(current==expected and store.durability_pair_confirmed(current),'MIGRATION_NOT_DURABLY_CONFIRMED')
    status=store.load_status()
    need(status['schema_version']=='2.0' and status['asset_count']==0 and status['invalid_record_count']==0,'MIGRATED_STATUS_SCOPE')
    # Match exactly one new original-byte backup; never create a second backup.
    from hioc.assets import BACKUP_RE
    initial=set(original['historical_journals'])
    candidates=[f for f in store.backup_dir.glob('assets-*.json') if str(f) not in initial]
    need(len(candidates)==1 and BACKUP_RE.fullmatch(candidates[0].name) is not None,'MIGRATION_BACKUP_COUNT')
    backup=candidates[0]
    value,raw=store.load_backup(backup.name)
    need(raw==prior_bytes and value==prior,'MIGRATION_BACKUP_BYTES')
    proof=dict(schema='2.0',asset_count=0,store_revision=1,prior_sha256=sha(prior_bytes),backup_name=backup.name,
        backup_sha256=sha(raw),store_sha256=sha(store.read_bytes(store.store_path)),
        status_sha256=sha(store.read_bytes(store.status_path)),marker_sha256=sha(store.read_bytes(store.transaction_status_path)),
        durability_confirmed=True)
    return proof,backup


def old_capture(p,t,ev,evidence):
    raw=p.read_capture(t,evidence,'before')
    value=json.loads(raw)
    need(canonical(value)==raw,'ORIGINAL_CAPTURE_NOT_CANONICAL')
    objects=ev._flatten(value)
    endpoint=ev._pe5_endpoint_observation(objects)
    need(endpoint['security_status']=='PASS','ORIGINAL_CAPTURE_SECURITY')
    # The interrupted predecessor retained raw capture bytes but not original
    # time bounds. Never reconstruct/fabricate an endpoint interval.
    return value,types.SimpleNamespace(_objects=objects,digest=sha(raw))


def public_diff_ids(ev,before,after,differences):
    mapping={sha(canonical(key)):key for key in set(before._objects)|set(after._objects)}
    out=[]
    for row in differences:
        if row['allowed']:continue
        key=mapping[row['object_sha256']]
        name,_,writer,_=ev._authority(key,'UNATTRIBUTED_'+row['object_sha256'][:12])
        out.append(dict(category=row['category'],artifact=name,declared_writer=writer,
            object_sha256=row['object_sha256']))
    return out


def historical_review(p,ev,old,current,backup):
    """Critical changes stop; producer/lock gaps remain explicitly unadjudicated.

    The fresh continuation does not retrospectively authorize or accept those
    changes. It has separate endpoints and primary result. Security changes to
    existing producer/lock objects are a hard stop, even in the elapsed gap.
    """
    differences=p.compare(ev,old,current,backup)
    keys={sha(canonical(k)):k for k in set(old._objects)|set(current._objects)}
    critical=[]
    for item in differences:
        if item['allowed']:continue
        a,b=item['before'],item['after']
        fa=a['fp'] if a else None;fb=b['fp'] if b else None
        # Natural independently scheduled data can change during elapsed time.
        # Do not infer its source or waive its differences. Refuse mode/owner/
        # type changes, deleted prior regular files, unsafe newly observed objects.
        safe_elapsed=(item['category'] in ('producer_state','locks') and fb is not None and
             (stat.S_ISREG(fb[2]) or stat.S_ISDIR(fb[2])) and (fb[3:5]==(1000,1000) or fa is not None and fa[3:5]==fb[3:5]==(0,0)) and
             not stat.S_IMODE(fb[2])&0o022 and (stat.S_ISDIR(fb[2]) or fb[5]==1) and
             (fa is None or fa[2:5]==fb[2:5] and (stat.S_ISDIR(fa[2]) and fa[:2]==fb[:2] or stat.S_ISREG(fa[2]))))
        if not safe_elapsed:critical.append(item['object_sha256'])
    return differences,critical


def fresh_differences(p,ev,before,after,backup):
    # Narrow continuation cannot change the already-migrated Asset store,
    # original backup, existing configuration, or other producer state.
    changes=p.compare(ev,before,after,backup)
    paths={sha(canonical(key)):key for key in set(before._objects)|set(after._objects)}
    admitted={('producer_state',str(p.HOME/p.ENGINE)),('producer_state',str(p.HOME/p.OBS)),
        ('producer_state',str(p.HOME/'state/incidents')),('locks',p.INCIDENT_LOCK)}
    admitted|={('configuration',str(p.PRIVATE/n)) for n in p.CONFIG_NAMES}
    for row in changes:row['allowed']=bool(row['allowed'] and paths[row['object_sha256']] in admitted)
    return changes


def context(p,t,ev,*,completed=False):
    global STAGE
    STAGE='RECONCILE_DELIVERY_AND_TRUST'
    d,controller,record=delivery_identity(p,t)
    q,binding,_,_,_,_=t.runtime_context()
    files=binding.PrivateFiles(str(p.PRIVATE),(1000,1000))
    evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    for n,digest in p.TRUST_HASHES.items():need(sha(t.read(files,n))==digest,'TRUST_FILE_DRIFT')
    profiles=t.profile_assessment()
    need(canonical(profiles)==t.read(files,'profiles.json'),'PROFILE_DRIFT')
    configs=p.scoped_configs(json.loads(t.read(files,'backend.disabled.json')),
        json.loads(t.read(files,'source.disabled.json')),profiles)
    from hioc.asset_policy import PolicyStore,PolicyService
    store=PolicyStore(p.HOME)
    need(store.lock_path==Path(p.ASSET_LOCK),'ASSET_LOCK_PATH_DRIFT')
    need(all(PolicyService(store).attachment(key)=='strong' for key in profiles),'COHORT_ATTACHMENT_DRIFT')
    STAGE='RECONCILE_MIGRATION'
    original,old=old_capture(p,t,ev,evidence)
    proof,backup=migration_proof(p,t,evidence,store,original,record)
    need(not os.path.lexists(p.HOME/'config/pe7_availability.json'),'OPERATIVE_CONFIG_UNEXPECTED')
    for lock in (p.ASSET_LOCK,p.INCIDENT_LOCK):p.safe_lock(lock)
    if not completed:
        for f in (p.HOME/p.ENGINE,p.HOME/p.OBS,*(p.PRIVATE/n for n in p.CONFIG_NAMES)):
            need(not os.path.lexists(f),'UNEXPECTED_ENGINE_OR_CONFIGURATION_NO_RETRY')
        need(not any(f.name.startswith(('after','receipt','continuation-')) for f in p.EVIDENCE.iterdir()),'CONTINUATION_EVIDENCE_EXISTS_NO_RETRY')
    return types.SimpleNamespace(d=d,controller=controller,record=record,binding=binding,files=files,evidence=evidence,
        store=store,configs=configs,original=original,old=old,proof=proof,backup=backup)


def assess(p,t,h,ev):
    global STAGE
    c=context(p,t,ev)
    STAGE='FRESH_READ_ONLY_CAPTURE'
    now,_=p.capture(h,ev,c.controller)
    changes,critical=historical_review(p,ev,c.old,now,c.backup)
    unknown=public_diff_ids(ev,c.old,now,changes)
    return dict(result='STOP_CRITICAL_HISTORICAL_DRIFT' if critical else 'READY_CONTINUE_WITHOUT_REMIGRATION',
        migration=c.proof,original_capture_sha256=c.old.digest,current_capture_sha256=now.digest,
        historical_difference_count=len(changes),historical_unadjudicated_count=len(unknown),
        historical_unadjudicated=unknown,critical_count=len(critical),
        original_interval='NOT_RETAINED_NO_RETROACTIVE_PASS',lock=lock_report(p.INCIDENT_LOCK),
        max_lock_wait_seconds=WAIT_SECONDS,engine_exists=False,recurring_activation=False)


def scoped_engine(p):
    from hioc.assets import AssetLock
    from hioc.availability_incidents import EngineState
    class BoundedEngine(EngineState):
        @contextlib.contextmanager
        def transaction(self):
            # Same writer/lock and held invariant as the installed EngineState;
            # only this isolated invocation's acquisition wait is extended.
            need(not self.held,'ENGINE_LOCK_NESTED')
            with AssetLock(self.incident_lock,shared=False,timeout=WAIT_SECONDS):
                self.held=True
                try:yield self
                finally:self.held=False
    return BoundedEngine(p.HOME/p.ENGINE,Path(p.INCIDENT_LOCK))


def initialize(p,engine):
    engine.initialize_explicitly()
    state=engine.read()
    need(state['cases']=={} and state['outbox']=={} and state['evaluations']=={} and state['legacy_active'] is None,'ENGINE_INITIALIZATION_DRIFT')
    os.mkdir(p.HOME/p.OBS,0o700)
    for directory in (p.HOME/p.OBS,(p.HOME/p.OBS).parent):
        fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(fd)
        finally:os.close(fd)


def continuation(p,t,h,ev,authority):
    global STAGE
    need(authority==AUTH,'AUTHORIZATION_REQUIRED')
    c=context(p,t,ev)
    with c.d.common_mutex(c.controller.fs):
        STAGE='WAIT_FOR_EXISTING_INCIDENT_LOCK'
        engine=scoped_engine(p)
        # Exactly one transaction, bounded wait. No repeated initialization or
        # migration. Hold the exact existing lock across the two fresh captures
        # and brief local writes; no cron changes and no killing its owner.
        with engine.transaction():
            STAGE='RECONCILE_UNDER_LOCK'
            need(not os.path.lexists(p.HOME/p.ENGINE) and not os.path.lexists(p.HOME/p.OBS),'ENGINE_ALREADY_PRESENT')
            proof,backup=migration_proof(p,t,c.evidence,c.store,c.original,c.record)
            need(proof==c.proof and backup==c.backup,'MIGRATION_CHANGED_DURING_WAIT')
            c.controller.observe()
            for name,digest in p.TRUST_HASHES.items():need(sha(t.read(c.files,name))==digest,'TRUST_FILE_DRIFT')
            need(t.read(c.files,'profiles.json')==canonical(c.configs[2]['policy_profiles']),'PROFILE_DRIFT')
            need(all(not os.path.lexists(p.PRIVATE/n) for n in p.CONFIG_NAMES),'FINITE_CONFIG_EXISTS_NO_RETRY')
            STAGE='CONTINUATION_BEFORE_CAPTURE'
            before,raw_before=p.capture(h,ev,c.controller)
            historical,critical=historical_review(p,ev,c.old,before,backup)
            need(not critical,'CRITICAL_HISTORICAL_PROTECTED_DRIFT')
            p.write_capture(t,c.evidence,'continuation-before',canonical(raw_before))
            STAGE='INITIALIZE_ONCE'
            initialize(p,engine)
            STAGE='FINITE_CONFIG_PREPARATION'
            for n,value in zip(p.CONFIG_NAMES,c.configs):t.write(c.files,n,canonical(value))
            need(not os.path.lexists(p.HOME/'config/pe7_availability.json'),'OPERATIVE_CONFIG_UNEXPECTED')
            STAGE='CONTINUATION_AFTER_CAPTURE'
            after,raw_after=p.capture(h,ev,c.controller)
            p.write_capture(t,c.evidence,'continuation-after',canonical(raw_after))
            need(before.ended_at<=after.started_at,'CAPTURE_ORDER_INVALID')
            changes=fresh_differences(p,ev,before,after,backup)
            checked,_=migration_proof(p,t,c.evidence,c.store,c.original,c.record)
            need(checked==proof,'MIGRATION_CHANGED_DURING_CONTINUATION')
            historical_unknown=public_diff_ids(ev,c.old,before,historical)
            report=dict(result='BOUNDED_CONTINUATION_PREPARED' if all(x['allowed'] for x in changes) else 'STOP_CONTINUATION_PROTECTED_DIFFERENCES',
                authorization=AUTH,migration=proof,initial_failure='AssetLockTimeout',
                original_capture_sha256=c.old.digest,original_interval='NOT_RETAINED_NO_RETROACTIVE_PASS',
                historical_differences=historical,historical_unadjudicated=historical_unknown,
                before=dict(sha256=before.digest,started_at=before.started_at,ended_at=before.ended_at),
                after=dict(sha256=after.digest,started_at=after.started_at,ended_at=after.ended_at),
                categories=list(ev.CATEGORIES),before_count=len(before._objects),after_count=len(after._objects),
                differences=changes,difference_count=len(changes),unauthorized_count=sum(not x['allowed'] for x in changes),
                fresh_unadjudicated=public_diff_ids(ev,before,after,changes),
                pe5_endpoint_evidence=[ev._pe5_endpoint_observation(x._objects) for x in (before,after)],
                engine_sha256=sha(c.store.read_bytes(p.HOME/p.ENGINE)),
                config_sha256={n:sha(t.read(c.files,n)) for n in p.CONFIG_NAMES},
                remigration=False,listener_started=False,evaluation_run=False,notifications=False,recurring_activation=False,
                original_migration_p_capture='INSUFFICIENT_EVIDENCE_REVIEW_REQUIRED')
            raw=canonical(report);t.write(c.evidence,'continuation-receipt.json',raw)
        return dict(result=report['result'],receipt_sha256=sha(raw),**{k:report[k] for k in (
            'migration','original_capture_sha256','original_interval','historical_unadjudicated','before','after','categories',
            'before_count','after_count','difference_count','unauthorized_count','fresh_unadjudicated',
            'engine_sha256','config_sha256','remigration','listener_started','evaluation_run','notifications','recurring_activation','original_migration_p_capture')})


def verify(p,t,h,ev):
    global STAGE
    c=context(p,t,ev,completed=True)
    STAGE='VERIFY_CONTINUATION_RECEIPT'
    raw=t.read(c.evidence,'continuation-receipt.json');r=json.loads(raw)
    need(r['result']=='BOUNDED_CONTINUATION_PREPARED' and r['authorization']==AUTH and r['migration']==c.proof and
         r['original_capture_sha256']==c.old.digest and r['original_interval']=='NOT_RETAINED_NO_RETROACTIVE_PASS','CONTINUATION_RECEIPT_NOT_CONFIRMED')
    caps=[]
    for label in ('before','after'):
        data=p.read_capture(t,c.evidence,'continuation-'+label)
        need(sha(data)==r[label]['sha256'],'CONTINUATION_CAPTURE_DRIFT')
        caps.append(types.SimpleNamespace(_objects=ev._flatten(json.loads(data))))
    changes=fresh_differences(p,ev,*caps,c.backup)
    historical,critical=historical_review(p,ev,c.old,caps[0],c.backup)
    need(not critical and canonical(historical)==canonical(r['historical_differences']) and
        canonical(changes)==canonical(r['differences']) and all(x['allowed'] for x in changes),'CONTINUATION_PROTECTED_RECEIPT_DRIFT')
    from hioc.availability_incidents import validate_state
    engine_raw=c.store.read_bytes(p.HOME/p.ENGINE);state=validate_state(json.loads(engine_raw))
    need(sha(engine_raw)==r['engine_sha256'] and state['cases']=={} and state['outbox']=={} and state['evaluations']=={} and
        state['legacy_active'] is None,'ENGINE_STATE_DRIFT')
    obs=p.HOME/p.OBS;info=obs.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==info.st_gid==1000 and stat.S_IMODE(info.st_mode)==0o700 and
        not any(obs.iterdir()),'OBSERVATION_DIRECTORY_DRIFT')
    for name,config in zip(p.CONFIG_NAMES,c.configs):
        data=t.read(c.files,name)
        need(data==canonical(config) and sha(data)==r['config_sha256'][name],'FINITE_CONFIG_DRIFT')
    return dict(result='BOUNDED_CONTINUATION_READ_ONLY_PASS',receipt_sha256=sha(raw),migration=c.proof,
        original_migration_p_capture=r['original_migration_p_capture'],historical_unadjudicated_count=len(r['historical_unadjudicated']),
        remigration=False,listener_started=False,evaluation_run=False,recurring_activation=False)


def main():
    global STAGE
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('action',choices=('assess','continue','verify'));a.add_argument('--authorization');args=a.parse_args()
    try:
        need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'TARGET_IDENTITY')
        p=previous();t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
        h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
        sys.path.insert(0,str(p.HOME/'pi4/lib'))
        result=assess(p,t,h,ev) if args.action=='assess' else (continuation(p,t,h,ev,args.authorization) if args.action=='continue' else verify(p,t,h,ev))
        print(canonical(result).decode(),flush=True);return int(result['result'].startswith('STOP'))
    except (Exception,KeyboardInterrupt) as error:
        code=str(error)
        if not re.fullmatch('[A-Z][A-Z0-9_]{0,127}',code):code=type(error).__name__
        print(canonical(dict(result='STOP_NO_AUTOMATIC_RETRY',stage=STAGE,error=code,lock=lock_report('/tmp/hioc-incident-engine.lock'),
            remigration=False,listener_started=False,recurring_activation=False,retained_state='PRESERVE_AND_REVIEW')).decode(),flush=True);return 1


if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Read-only review of the exact stopped PE74 continuation; never retry writes."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys
import types

PARENT='cdc4eacbde2a0f0094fcff762b16ed758888d035'
RUNNER='tools/pe74_bounded_continue.py'
RUNNER_SHA='59126130b275f95dbfcaf9611a4fe62504dd55e6b4743805536fe2c7d53f49d3'
HOME=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
RECEIPT='a35b571c74d5bafcdff860fecefa8fa74c991407927f0fc6cd88d9372857942c'
CAPTURES={'before':'a4d678b54d74783230a385a217bd9d29da4fe95351c12f215980599d2ce441cd',
          'after':'f632843c4df53db62fa7c580ed2825abdd6f4f1ade72c583d2b6965e68bccdb3'}
ENGINE='a29f256804990d61c6cda72b5604bbfe89ada96a137d2530139e70a83520eb9e'
CONFIGS={'backend.bounded.json':'529162a5443341444c67ca5df42f84fe78cba998da22fbb67b0c5e754d2f1c85',
         'source.bounded.json':'40d3e55f26586b6fda7f2fd2d76f200440e894102b00f38c0b61d969e1aba679',
         'engine.bounded.json':'e51a632f9b9e01283d0a8431b6b2e13d1dfeea6fb53c139e198127098571365e'}
HISTORY='pi4/bin/hioc-history-engine.py'
HISTORY_SHA='fccc6dda133d4d1bd545906bb25e3aac83b6c4232768d5f21afcb62802f80b23'
HISTORY_LOCK='/tmp/hioc-history-engine.lock'
# Exact source order, not receipt order.
NAMES=('state/forecast.json','state/statistics.json','state/history_status.json')
IDS=('d9dcca69a432ce6d607e3b2615d439a6f66397d4e72ed120954b8db1292e6005',
     'ea16d4d7828c09a27b332044f21f76293cb59ea2f54cf51a5a53e45118c7d0de',
     '3c818a1eb2792df1df54cc873f88fcb54ebd3750aefbefce84e45007270b3924')
LEGACY={
 '20896fea7862789da2bdc63acc4857c0c833c6538714d64a44212f0a559afa89':'state/incident_engine_status.json',
 '45020733c4fda494e67a71cb7c927c8fbb2b30873894e6abf8f425236283c77a':'state/incidents/active.json',
 '6d3bdeba85d86dda8b4e6b9438bb8336165b0f762beda39928eaa70f95146cde':'state/incidents/history.json',
 '3f5d97a94c7921f6f754515aa35bfd0ec1b128f1c5883b3af58e814298edb589':'state/incidents/summary.json'}

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
class Stop(ValueError):pass
def need(x,code):
    if not x:raise Stop(code)
def ns(s):
    x=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
    need(x.utcoffset()==dt.timedelta(0),'CAPTURE_TIMEZONE')
    diff=x-dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
    return (diff.days*86400+diff.seconds)*10**9+diff.microseconds*1000

def predecessor():
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',PARENT+':'+RUNNER],cwd=SOURCE,timeout=20)
    need(sha(raw)==RUNNER_SHA,'CONTINUATION_RUNNER_DRIFT')
    m=types.ModuleType('pe74_completed_continuation');m.__file__=str(SOURCE/RUNNER)
    sys.modules[m.__name__]=m;exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def history_fingerprints(caps,r):
    lo=ns(r['before']['started_at']);hi=ns(r['after']['ended_at'])
    rows=[]
    for path,ident in zip(NAMES,IDS):
        key=('producer_state',str(HOME/path))
        need(sha(canonical(key))==ident,'HISTORY_PATH_BINDING')
        a,b=(cap._objects[key].fp for cap in caps)
        need(a[:6]==b[:6] and stat.S_ISREG(b[2]) and b[3:6]==(1000,1000,1) and
             not stat.S_IMODE(b[2])&0o022 and b[6]>0,'HISTORY_METADATA_CHANGE_UNSAFE')
        need(a[7]<b[7] and a[8]<b[8] and lo<=b[7]<=hi and lo<=b[8]<=hi,
             'HISTORY_WRITE_OUTSIDE_CAPTURE')
        rows.append(dict(path=path,object_sha256=ident,mode=oct(stat.S_IMODE(b[2])),
                         before_mtime_ns=a[7],after_mtime_ns=b[7],after_ctime_ns=b[8]))
    times=[row['after_mtime_ns'] for row in rows]
    need(times==sorted(times),'HISTORY_WRITE_ORDER')
    return rows

def cron_command(raw):
    lines=[]
    for line in raw.decode('utf-8').splitlines():
        fields=line.split(maxsplit=5)
        if len(fields)!=6 or fields[:5]!=['*/5','*','*','*','*']:continue
        if str(HOME/HISTORY) not in fields[5]:continue
        args=shlex.split(fields[5])
        if (str(HOME/HISTORY) in args and HISTORY_LOCK in args and
            any(Path(a).name=='flock' for a in args) and ('-n' in args or '--nonblock' in args)):
            lines.append(fields[5])
    need(len(lines)==1,'HISTORY_CRON_COMMAND_NOT_UNIQUE')
    return lines[0]

def launch_matches(raw,command,earliest,latest):
    matches=set()
    for line in raw.splitlines():
        row=json.loads(line)
        if row.get('MESSAGE')!='(jazofv1) CMD ('+command+')':continue
        timestamp=int(row['__REALTIME_TIMESTAMP'])*1000
        if earliest<=timestamp<=latest:matches.add(timestamp)
    return sorted(matches)

def history_review(p,h,caps,r):
    # Corroboration only: normal source + exact schedule + native invocation +
    # recorded ordered metadata; no claim of exclusive writer or historical PASS.
    report={'result':'INCOMPLETE','exclusive_writer_proven':False}
    try:
        rows=history_fingerprints(caps,r);report['files']=rows
        fp,digest=h.code_identity(HOME/HISTORY,None)
        report['runtime_source_sha256']=digest
        need(digest==HISTORY_SHA and fp[3:5]==[1000,1000],'HISTORY_SOURCE_DRIFT')
        rc,raw,err=h.command(['/usr/bin/crontab','-l'])
        need(rc==0,'HISTORY_CRONTAB_UNAVAILABLE')
        expected=(rc,sha(raw),sha(err))
        need(all(cap._objects[('user_crontab','@user_crontab')].control==expected for cap in caps),
             'HISTORY_CRONTAB_CAPTURE_DRIFT')
        cmd=cron_command(raw);report['cron_command_sha256']=sha(cmd.encode())
        latest=rows[0]['after_mtime_ns'];earliest=ns(r['before']['started_at'])-30*10**9
        args=['/usr/bin/journalctl','--unit=cron.service','--since=@'+str(earliest//10**9),
              '--until=@'+str(latest//10**9+1),'--no-pager','--output=json']
        matches=[]
        for prefix in ([],['/usr/bin/sudo','-n']):
            result=subprocess.run(prefix+args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
            if result.returncode==0 and len(result.stdout)<=2**20:
                matches=launch_matches(result.stdout,cmd,earliest,latest)
                if matches:break
        report['matching_launches_epoch_ns']=matches
        need(len(matches)==1,'HISTORY_NATIVE_LAUNCH_NOT_CORROBORATED')
        report['result']='CORROBORATED_SCHEDULED_HISTORY_WRITES'
    except Exception as e:
        report['error']=str(e) if isinstance(e,Stop) else type(e).__name__
    return report

def review(cont,p,t,h,ev):
    c=cont.context(p,t,ev,completed=True)
    raw=t.read(c.evidence,'continuation-receipt.json');r=json.loads(raw)
    need(sha(raw)==RECEIPT and raw==canonical(r),'CONTINUATION_RECEIPT_DRIFT')
    need(r['result']=='STOP_CONTINUATION_PROTECTED_DIFFERENCES' and r['authorization']==cont.AUTH and
         r['migration']==c.proof and r['original_capture_sha256']==c.old.digest and
         r['original_interval']=='NOT_RETAINED_NO_RETROACTIVE_PASS' and
         r['original_migration_p_capture']=='INSUFFICIENT_EVIDENCE_REVIEW_REQUIRED' and
         all(r[k] is False for k in ('remigration','listener_started','evaluation_run','notifications','recurring_activation')),
         'CONTINUATION_RECEIPT_SCOPE')
    caps=[]
    for label,digest in CAPTURES.items():
        data=p.read_capture(t,c.evidence,'continuation-'+label)
        need(sha(data)==r[label]['sha256']==digest and canonical(json.loads(data))==data,'CAPTURE_DRIFT')
        caps.append(types.SimpleNamespace(_objects=ev._flatten(json.loads(data))))
    need(ns(r['before']['ended_at'])<=ns(r['after']['started_at']) and
         [len(cap._objects) for cap in caps]==[18380,18385],'CAPTURE_SCOPE')
    changes=cont.fresh_differences(p,ev,*caps,c.backup)
    historical,critical=cont.historical_review(p,ev,c.old,caps[0],c.backup)
    unknown=cont.public_diff_ids(ev,c.old,caps[0],historical)
    fresh=cont.public_diff_ids(ev,*caps,changes)
    need(not critical and canonical(historical)==canonical(r['historical_differences']) and
         canonical(changes)==canonical(r['differences']) and unknown==r['historical_unadjudicated'] and
         fresh==r['fresh_unadjudicated'] and len(changes)==9 and len(unknown)==25 and
         {row['object_sha256'] for row in fresh}==set(IDS),'DIFFERENCE_SCOPE_DRIFT')
    from hioc.availability_incidents import validate_state
    engine=c.store.read_bytes(p.HOME/p.ENGINE);state=validate_state(json.loads(engine))
    need(sha(engine)==r['engine_sha256']==ENGINE and all(state[k]=={} for k in ('cases','outbox','evaluations')) and
         state['legacy_active'] is None,'ENGINE_STATE_DRIFT')
    obs=p.HOME/p.OBS;info=obs.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==info.st_gid==1000 and stat.S_IMODE(info.st_mode)==0o700 and
         not any(obs.iterdir()),'OBSERVATION_DIRECTORY_DRIFT')
    need(r['config_sha256']==CONFIGS,'FINITE_CONFIG_RECEIPT_DRIFT')
    for name,config in zip(p.CONFIG_NAMES,c.configs):
        data=t.read(c.files,name)
        need(data==canonical(config) and sha(data)==CONFIGS[name],'FINITE_CONFIG_DRIFT')
    history=history_review(p,h,caps,r)
    return dict(result='PRIMARY_PREPARATION_READ_ONLY_PASS',receipt_sha256=RECEIPT,
        migration=c.proof,engine_sha256=ENGINE,config_sha256=CONFIGS,history_attribution=history,
        fresh_unadjudicated_count=3,historical_unadjudicated_count=25,
        historical_path_bindings={**dict(zip(IDS,NAMES)),**LEGACY},
        original_migration_p_capture=r['original_migration_p_capture'],
        original_stop_preserved=True,production_mutated=False,recurring_activation=False,
        listener_started=False,approval_or_acceptance_inferred=False)

def main():
    try:
        need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'TARGET_IDENTITY')
        cont=predecessor();p=cont.previous()
        t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
        h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
        sys.path.insert(0,str(p.HOME/'pi4/lib'))
        print(canonical(review(cont,p,t,h,ev)).decode(),flush=True);return 0
    except Exception as e:
        code=str(e) if isinstance(e,Stop) else type(e).__name__
        print(canonical(dict(result='STOP_READ_ONLY_REVIEW',error=code,production_mutated=False,recurring_activation=False)).decode(),flush=True)
        return 1

if __name__=='__main__':sys.exit(main())

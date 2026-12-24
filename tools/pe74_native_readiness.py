#!/usr/bin/env python3
"""PE74 successor readiness: bounded reads only, no migration, UI write or activation."""
import csv
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import types

HOME=Path('/home/jazofv1/hioc')
SOURCE=Path('/home/jazofv1/hioc-release-source')
REVIEW_COMMIT='ce07505f0b9af3b0aa2a83dd27a647d806c13134'
REVIEW_SHA='da5da1bd7eaf53d43b787ede2ab497f3b8eeeef7137b5b0b306e4facef74c547'
# Exact values supplied by the independent native review, not reconstructed
# historic capture endpoints.
WRITES=(1797690611638094054,1797690912470390056)
PI5_MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
PI5_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
PI5_ROOT=Path('/data')/('.hioc-pe73-completion-'+PI5_MANIFEST[:16])
LIMIT=2*1024*1024
STAGE='ENTRY'

class Stop(ValueError):pass
def need(value,code):
    if not value:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def stamp(value):
    val=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    need(val.utcoffset() is not None,'TIMESTAMP_OFFSET_REQUIRED')
    return int(val.timestamp())
def iso(value):return dt.datetime.fromtimestamp(value,dt.timezone.utc).isoformat()
def fingerprint(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns)

def anchored(path,owner,limit=LIMIT,*,csv_tail=False):
    """No-follow complete regular-file read, stable security/identity."""
    path=Path(path);need(path.is_absolute(),'ABSOLUTE_PATH_REQUIRED')
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    handles=[fd];links=[]
    try:
        for part in path.parent.parts[1:]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            handles.append(child);links.append((fd,part,child));fd=child
            info=os.fstat(fd);need(info.st_uid in (0,owner[0]) and not info.st_mode&0o022,'UNSAFE_ANCESTOR')
        leaf=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
        handles.append(leaf)
        info=os.fstat(leaf);before=fingerprint(info)
        need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and (info.st_uid,info.st_gid)==owner and
             not info.st_mode&0o022 and 0<info.st_size and (csv_tail or info.st_size<=limit),'UNSAFE_OR_OVERSIZE_FILE')
        header=b''
        expected=info.st_size
        if csv_tail and info.st_size>limit:
            head=os.read(leaf,65536)
            need(b'\n' in head,'HISTORY_HEADER_LIMIT')
            header=head.split(b'\n',1)[0]+b'\n'
            os.lseek(leaf,info.st_size-limit,os.SEEK_SET)
            expected=limit
        raw=bytearray()
        while len(raw)<=limit:
            chunk=os.read(leaf,min(65536,limit+1-len(raw)))
            if not chunk:break
            raw.extend(chunk)
        need(len(raw)==expected and before==fingerprint(os.fstat(leaf))==
             fingerprint(os.stat(path.name,dir_fd=fd,follow_symlinks=False)),'READ_IDENTITY_DRIFT')
        for parent,name,child in links:
            a=os.fstat(child);b=os.stat(name,dir_fd=parent,follow_symlinks=False)
            need((a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid)==(b.st_dev,b.st_ino,b.st_mode,b.st_uid,b.st_gid),'ANCESTOR_DRIFT')
        if header:
            need(b'\n' in raw,'HISTORY_TAIL_ROW_BOUNDARY')
            raw=header+bytes(raw).split(b'\n',1)[1]
        return bytes(raw),before
    finally:
        for f in reversed(handles):os.close(f)

def matches(raw,writes=WRITES):
    """Only disclose exact sampling start timestamps near the two known writes."""
    rows=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))
    need(rows.fieldnames is not None and rows.fieldnames.count('timestamp')==1,'HISTORY_CSV_SCHEMA')
    out=[[] for _ in writes]
    for row in rows:
        value=row.get('timestamp')
        if not value:continue
        try:t=stamp(value)
        except (ValueError,TypeError):continue
        for i,w in enumerate(writes):
            if 0<=w//10**9-t<=45:out[i].append(t)
    return out

def pi3():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    STAGE='EXACT_RETENTION_REVIEW'
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',REVIEW_COMMIT+':tools/pe74_preparation_review.py'],cwd=SOURCE,timeout=20)
    need(sha(raw)==REVIEW_SHA,'REVIEW_RUNNER_DRIFT')
    module=types.ModuleType('pe74_receipt_bound_review');module.__file__=str(SOURCE/'tools/pe74_preparation_review.py')
    sys.modules[module.__name__]=module;exec(compile(raw,module.__file__,'exec'),module.__dict__)
    # No re-run of the original review or captures: bind the saved receipt only.
    cont=module.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    # The private reader is the same accepted native primitive.
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    q,binding,_,_,_,_=t.runtime_context()
    evidence=binding.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    rr=t.read(evidence,'continuation-receipt.json')
    need(sha(rr)==module.RECEIPT,'RETAINED_RECEIPT_DRIFT')
    record=json.loads(rr)
    changes={x['object_sha256']:x for x in record['differences'] if not x['allowed']}
    first=changes[module.IDS[0]]
    need((first['before']['fp'][7],first['after']['fp'][7])==WRITES,'NATIVE_TIMESTAMP_DRIFT')
    samples={};errors={}
    for name in ('network','host'):
        try:
            data,_=anchored(HOME/'history'/(name+'.csv'),(1000,1000),csv_tail=True)
            samples[name]=matches(data)
        except Exception as e:errors[name]=str(e) if isinstance(e,Stop) else type(e).__name__
    paired=[]
    if len(samples)==2:
        for a,b in zip(samples['network'],samples['host']):
            paired.append([iso(x) for x in a] if a==b and len(a)==1 else [])
    # Retained data is corroboration, not exclusive writer or invocation proof.
    result='TWO_CONSECUTIVE_RETAINED_HISTORY_SAMPLES_CORROBORATED' if len(paired)==2 and all(paired) else 'RETAINED_HISTORY_EVIDENCE_INCOMPLETE'
    return dict(result=result,paired_samples_utc=paired,errors=errors,receipt_sha256=module.RECEIPT,
        launch_journal_previously_not_corroborated=True,exclusive_writer_proven=False,
        original_migration_p_capture='INSUFFICIENT_EVIDENCE_REVIEW_REQUIRED',production_mutated=False,
        recurring_activation=False,automatic_retry=False)

def pi5():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    STAGE='EXISTING_DURABLE_TOOLKIT'
    runner=PI5_ROOT/'tools/pe73_completion.py'
    raw,_=anchored(runner,(0,0),1048576);need(sha(raw)==PI5_RUNNER,'PI5_RUNNER_DRIFT')
    c=types.ModuleType('pe74_pi5_readiness_toolkit');c.__file__=str(runner);sys.modules[c.__name__]=c
    exec(compile(raw,str(runner),'exec'),c.__dict__)
    c.toolkit(PI5_MANIFEST)
    q,b=c.environment('pi5');files,plan,ctx,fs=c.private(q,b,'pi5')
    STAGE='EXISTING_HA_TRUST'
    trust=b.TrustSide('ha',files,b.native_packet(files,files.parent+'/packet.json'),core_root=fs._root)
    with trust.context():pass
    need(plan['backend_address']=='192.168.100.252' and plan['backend_port']==18443 and
         plan['ha_address']=='192.168.100.251' and plan['frontend_origin']=='http://192.168.100.251:8123','BOUND_ENDPOINT_DRIFT')
    STAGE='CONFIGURATION_ACTIVATION_BASELINE'
    with fs._directory('') as parent:
        fd=os.open('configuration.yaml',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
        try:
            info=os.fstat(fd);fp=fingerprint(info)
            need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
                 (info.st_uid,info.st_gid)==fs._core and not info.st_mode&0o022,'HA_CONFIGURATION_SECURITY')
            fs._acl(fd);config=fs._read_fd(fd)
            need(len(config)>0 and fp==fingerprint(os.fstat(fd))==
                 fingerprint(os.stat('configuration.yaml',dir_fd=parent,follow_symlinks=False)),'HA_CONFIGURATION_DRIFT')
            fs._acl(fd)
        finally:os.close(fd)
    # These are lexical observations, not a substitute for HA's YAML loader.
    import re
    source=config.decode('utf-8')
    active=[line for line in source.splitlines() if line.strip() and not line.lstrip().startswith('#')]
    mentions=sum(bool(re.search(r'\bhioc_operator\b',line)) for line in active)
    includes=sum('!include' in line for line in active)
    STAGE='CURRENT_UI_AND_SERVICE_BOUNDARY'
    j=fs.load();need(j['state']=='DELIVERED_DISABLED' and j['pending'] is None,'HA_DELIVERY_NOT_TERMINAL')
    for source_name,target in b.d.FILES.items():
        need(sha(fs.read(target,0o644))==b.d.MANIFEST[source_name][0],'INSTALLED_HA_PAYLOAD_DRIFT')
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        services=api.call({'type':'get_services'});components=api.call({'type':'get_config'})['components']
        dashboard=api.call({'type':'lovelace/config','url_path':b.d.DASHBOARD})
        resources=api.call({'type':'lovelace/resources/list'})
    count=card_count(dashboard,b.d.CARD)
    same_resource=sum(x==j['resource'] for x in resources)
    url_count=sum(x.get('url')=='/local/hioc-asset-editor.js' for x in resources if isinstance(x,dict))
    need('hioc_operator' not in services and 'hioc_operator' not in components,'UNEXPECTED_HA_ACTIVATION')
    need(count==1 and same_resource==1 and url_count==1,'HA_CARD_OR_RESOURCE_DRIFT')
    fs._live()
    return dict(result='HA_BOUNDED_UI_ACTIVATION_BASELINE_OBSERVED',configuration_sha256=sha(config),
        configuration_owner=list(fs._core),configuration_mode=oct(stat.S_IMODE(info.st_mode)),
        configuration_bytes=len(config),literal_hioc_operator_mentions=mentions,include_directive_line_count=includes,
        yaml_semantics_not_inferred=True,installed_payloads=len(b.d.FILES),card_count=count,
        resource_count=url_count,dashboard_matches_delivery=dashboard==j['observation']['after'],
        current_dashboard_sha256=sha(canonical(dashboard)),operator_loaded=False,operator_services_present=False,
        local_trust_verified=True,ha_observation_granted=False,production_mutated=False,recurring_activation=False,
        restart_attempted=False,automatic_retry=False)

def card_count(value,expected):
    if isinstance(value,dict):
        return int(value==expected)+sum(card_count(v,expected) for v in value.values())
    if isinstance(value,list):return sum(card_count(v,expected) for v in value)
    return 0

def main():
    try:
        need(len(sys.argv)==2 and sys.argv[1] in ('pi3','pi5'),'ROLE_REQUIRED')
        out=pi3() if sys.argv[1]=='pi3' else pi5()
        print(canonical(out).decode(),flush=True);return 0
    except Exception as e:
        error=str(e) if isinstance(e,Stop) else type(e).__name__
        print(canonical(dict(result='STOP_READ_ONLY_READINESS',stage=STAGE,error=error,
            production_mutated=False,recurring_activation=False,automatic_retry=False)).decode(),flush=True);return 1
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""One finite, operator-only PE74 UI session. No ongoing service or evaluation."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import stat
import subprocess
import sys
import time
import types

SOURCE=Path('/home/jazofv1/hioc-release-source')
HOME=Path('/home/jazofv1/hioc')
READINESS_COMMIT='7927616b17d811d48148a88cfe037ced21a4d2d7'
READINESS_SHA='9988eb963e4b4fbfb3dd51579ea4d8892f70d0d1b721b8d5dc885862f6f22f5c'
REVIEW_COMMIT='ce07505f0b9af3b0aa2a83dd27a647d806c13134'
REVIEW_SHA='da5da1bd7eaf53d43b787ede2ab497f3b8eeeef7137b5b0b306e4facef74c547'
HA_MANIFEST='42e517344ddee62bd82900400bd2bbb3bcc5610c7263eb1d2cc5293fbaf47f97'
HA_RUNNER='6eb0d3db5c93d9b4694d00c87d97a6195929ec813fdd383517be57052af560a4'
HA_TOOLKIT=Path('/data/.hioc-pe73-completion-'+HA_MANIFEST[:16])
HA_TX=Path('/data/.hioc-pe74-operator-session-v1')
HA_BEFORE='8354458bbd56ee9e1edea43f926d9825c36423a0b66b9934bc85037fe51501f1'
INITIAL_STORE_SHA='a8605d0cd7d4ccb92174ec99aa40bde5f6f69a1439d55ae9f0f173bb231ba6b3'
HA_DASHBOARD='a9504b3ef9e5c71f97ca1dd29558967a7649e67f0db2e3a629a0b617c68a5568'
AUTH='PE74_OPERATOR_ONLY_TWO_CREATIONS_APPROVED'
OPS=frozenset(('get','create','result','availability_status'))
SERVICES={'get_policy','create_asset_policy','update_asset_policy','get_operation_result','get_availability_status'}
BACKEND_SECONDS=2400
UI_SECONDS=900
PREFIX='operator-session-v1-'
HA_INCLUDE=PREFIX+'ha.json'
MAX=1048576
STAGE='ENTRY'

class Stop(ValueError):pass
def need(x,code):
    if not x:raise Stop(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def public(x):print(canonical(x).decode(),flush=True)
def code(e):return str(e) if isinstance(e,Stop) else type(e).__name__
def fp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def anchor(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid)
def no_acl(fd):
    import errno
    for key in ('system.posix_acl_access','system.posix_acl_default'):
        try:os.getxattr(fd,key)
        except OSError as e:need(e.errno==errno.ENODATA,'ACL_UNKNOWN')
        else:raise Stop('ACL_PRESENT')

def read_fd(fd,max_size=MAX):
    raw=bytearray()
    while len(raw)<=max_size:
        b=os.read(fd,min(65536,max_size+1-len(raw)))
        if not b:break
        raw.extend(b)
    need(0<len(raw)<=max_size,'READ_SIZE');return bytes(raw)

def read_at(parent,name,owner,mode,max_size=MAX):
    need('/' not in name and name not in ('','.','..'),'LEAF_NAME')
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
    try:
        st=os.fstat(fd);before=fp(st)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_uid,st.st_gid)==owner and
             stat.S_IMODE(st.st_mode)==mode and 0<st.st_size<=max_size,'FILE_SECURITY')
        no_acl(fd);raw=read_fd(fd,max_size)
        need(len(raw)==st.st_size and before==fp(os.fstat(fd))==fp(os.stat(name,dir_fd=parent,follow_symlinks=False)),'FILE_DRIFT')
        no_acl(fd);return raw,before
    finally:os.close(fd)

def new_at(parent,name,raw,mode=0o600):
    need('/' not in name and name not in ('','.','..') and 0<len(raw)<=MAX,'NEW_FILE_SCOPE')
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode,dir_fd=parent)
    try:
        os.fchmod(fd,mode);no_acl(fd)
        with os.fdopen(fd,'wb',closefd=False) as f:f.write(raw);f.flush();os.fsync(fd)
        need(stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_nlink==1,'NEW_FILE_SECURITY')
    finally:os.close(fd)
    os.fsync(parent)

def load_module(name,raw,path,expected):
    need(sha(raw)==expected,'MODULE_IDENTITY_DRIFT')
    m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def git_module(name,commit,path,expected):
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',commit+':'+path],cwd=SOURCE,timeout=20)
    return load_module(name,raw,SOURCE/path,expected)

def narrowed(value):
    """Stock adapter, exact two-ID ACL, only read and explicit create routes."""
    required={'enabled','bind_address','port','ha_address','server_certificate','server_key','client_ca','issuer_trusts'}
    need(set(value)==required|{'observation_trusts','profile_file','local_observation_trust'} and
         value['enabled'] is True and value['bind_address']=='192.168.100.252' and
         value['ha_address']=='192.168.100.251' and value['port']==18443,'BOUNDED_BACKEND_SHAPE')
    out={k:copy.deepcopy(value[k]) for k in required}
    need(len(out['issuer_trusts'])==1,'OPERATOR_ISSUER_SCOPE')
    trust=out['issuer_trusts'][0];need(trust['enabled'] is True and len(trust['actors'])==1,'OPERATOR_ACTOR_SCOPE')
    for actor,grants in trust['actors'].items():
        need(set(grants)==OPS|{'update'} and all(type(x) is list and len(x)==2 and len(set(x))==2 for x in grants.values())
             and all(x==grants['get'] for x in grants.values()),'TWO_ASSET_GRANT_SCOPE')
        trust['actors'][actor]={k:v for k,v in grants.items() if k in OPS}
    return out

def wait_tty(seconds,prompt,proc=None):
    print(prompt,flush=True);end=time.monotonic()+seconds
    with open('/dev/tty','r') as tty:
        while time.monotonic()<end:
            if proc is not None and proc.poll() is not None:return 'CHILD_EXITED'
            wait=max(0,min(1,end-time.monotonic()))
            if select.select([tty],[],[],wait)[0]:
                value=tty.readline().strip()
                if value in ('DONE','STOP'):return value
                print('Enter DONE when finished, or STOP to close.',flush=True)
    return 'TIME_LIMIT'

def confirm():
    with open('/dev/tty','r') as tty:
        print('Type '+AUTH+' to authorize the exact finite operation:',flush=True)
        need(tty.readline().strip()==AUTH,'AUTHORIZATION_REQUIRED')

def ports(proc):
    raw=subprocess.check_output(['/usr/bin/ss','-H','-ltnp','sport = :18443'],timeout=10)
    if not raw.strip():return False
    rows=raw.decode().splitlines();need(len(rows)==1 and '192.168.100.252:18443' in rows[0],'LISTENER_BINDING')
    ids=re.findall(r'pid=(\d+)',rows[0]);need(bool(ids),'LISTENER_OWNER_UNOBSERVED')
    need(all(os.getpgid(int(pid))==proc.pid for pid in ids),'LISTENER_OWNER_DRIFT');return True

def close_child(proc):
    if proc.poll() is None:
        proc.terminate()  # GNU timeout propagates to only its launched child.
        try:proc.wait(timeout=12)
        except subprocess.TimeoutExpired:
            # Exact newly created owned process group, never a legacy process.
            need(os.getpgid(proc.pid)==proc.pid,'OWNED_PROCESS_GROUP_DRIFT')
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)

def check_created(store,prior,new,backups,allowed,issuer_digest,actor_digest):
    from hioc.availability_contract import digest
    from hioc.assets import OPERATOR_FIELDS
    ids=set(new['assets']);n=len(ids)
    need(ids<=set(allowed) and new['schema_version']=='2.0' and new['store_epoch']==prior['store_epoch'] and
         new['store_revision']==prior['store_revision']+n and new['asset_count']==n,'ASSET_CREATION_SCOPE')
    for key,rec in new['assets'].items():
        need(rec['revision']==1 and rec['update_source']=='operator_ha' and
             all(rec[f] is None for f in OPERATOR_FIELDS) and rec['expected_availability'] is allowed[key] and
             rec['infrastructure_device'] is False and rec['infrastructure_type'] is None,'UNEXPECTED_CREATED_POLICY')
    # Each actual commit's native backup retains the full preceding store, so
    # the first immutable receipt can be proven even if its TTL later expires.
    need(len(backups)==n,'CREATION_BACKUP_COUNT')
    history={}
    for path in backups:
        v,raw=store.load_backup(path.name);rev=v['store_revision']
        need(rev not in history,'DUPLICATE_CREATION_BACKUP');history[rev]=(v,raw)
    seq=[history[prior['store_revision']+i][0] for i in range(n)]+[new]
    need(seq[0]==prior,'CREATION_PRIOR_MISMATCH')
    if n:need(sha(history[prior['store_revision']][1])==INITIAL_STORE_SHA,'CREATION_PRIOR_BYTES')
    receipts=[]
    for a,b in zip(seq,seq[1:]):
        added=set(b['assets'])-set(a['assets'])
        need(len(added)==1 and all(b['assets'][k]==v for k,v in a['assets'].items()),'CREATION_CHAIN')
        key=next(iter(added));found=[r for r in b['policy_requests'] if r['asset_id']==key and
                r['committed_store_revision']==b['store_revision']]
        need(len(found)==1,'CREATION_RECEIPT_MISSING')
        r=found[0]
        need(r['issuer_digest']==issuer_digest and r['actor_digest']==actor_digest and r['outcome']=='changed' and
             r['committed_revision']==1,'CREATION_RECEIPT_SCOPE')
        payload=dict(asset_id=key,store_epoch=a['store_epoch'],expected_store_revision=a['store_revision'],
            expected_revision=None,operation_id=r['operation_id'],fields=dict(expected_availability=allowed[key],
            infrastructure_device=False,infrastructure_type=None))
        need(r['request_sha256']==digest(payload),'CREATION_REQUEST_FIELDS_DRIFT')
        receipts.append({'asset_ref':digest(key),'receipt_sha256':digest(r),'revision':1,'store_revision':b['store_revision'],
                         'expected_availability':allowed[key]})
    return receipts

def pi3():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    STAGE='BOUND_PREPARED_STATE'
    r=git_module('pe74_prior_review',REVIEW_COMMIT,'tools/pe74_preparation_review.py',REVIEW_SHA)
    cont=r.predecessor();p=cont.previous()
    t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    h=p.source_module(p.BASE,p.CAPTURE_TOOL,p.CAPTURE_SHA);ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    sys.path.insert(0,str(p.HOME/'pi4/lib'))
    c=cont.context(p,t,ev,completed=True)
    need(sha(t.read(c.evidence,'continuation-receipt.json'))==r.RECEIPT,'PRIOR_RECEIPT_DRIFT')
    for name,digest in r.CONFIGS.items():need(sha(t.read(c.files,name))==digest,'PREPARED_CONFIG_DRIFT')
    engine=c.store.read_bytes(p.HOME/p.ENGINE);need(sha(engine)==r.ENGINE and not any((p.HOME/p.OBS).iterdir()),'ENGINE_OR_OBSERVATION_DRIFT')
    need(not any(x.name.startswith(PREFIX) for x in p.EVIDENCE.iterdir()),'OPERATOR_SESSION_ALREADY_EXISTS')
    config=narrowed(json.loads(t.read(c.files,'backend.bounded.json')))
    from hioc.availability_contract import digest
    from hioc.availability_local_source import TARGET,PEER
    trust=config['issuer_trusts'][0];actor=next(iter(trust['actors']))
    ids=trust['actors'][actor]['get'];by_ref={digest(k):k for k in ids}
    need(set(by_ref)=={TARGET,PEER},'QUALIFIED_COHORT_DRIFT')
    allowed={by_ref[TARGET]:True,by_ref[PEER]:False}
    print('Target (Wyze Regleta), Expected ON: '+by_ref[TARGET],flush=True)
    print('Peer (Office Main Light 1), Expected OFF: '+by_ref[PEER],flush=True)
    print('Both infrastructure OFF, type unassigned. No update or observation grant.',flush=True)
    confirm()
    STAGE='PROSPECTIVE_CAPTURE'
    with c.d.common_mutex(c.controller.fs):
        prior=c.store.load_store()
        need(c.store.durability_pair_confirmed(prior) and sha(c.store.read_bytes(c.store.store_path))==c.proof['store_sha256'],'PRE_SESSION_STORE_DRIFT')
        before,raw=p.capture(h,ev,c.controller)
        p.write_capture(t,c.evidence,PREFIX+'before',p.canonical(raw))
        t.write(c.evidence,PREFIX+'backend.json',canonical(config))
        t.write(c.evidence,PREFIX+'intent.json',canonical(dict(authorization=AUTH,before_sha256=before.digest,
            before_started_at=before.started_at,before_ended_at=before.ended_at,backend_sha256=sha(canonical(config)),
            maximum_seconds=BACKEND_SECONDS,operations=sorted(OPS),cohort_refs=sorted(by_ref),prior_sha256=c.proof['store_sha256'])))
        initial=set(c.store.backup_dir.glob('assets-*.json'))
        STAGE='FINITE_OPERATOR_LISTENER'
        proc=None;reason='START_FAILURE';failure=None;ready=False
        try:
            proc=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s',str(BACKEND_SECONDS)+'s',
                sys.executable,'-I','-B',str(p.HOME/'pi4/bin/hioc-availability-adapter.py'),
                '--home',str(p.HOME),'--configuration',str(p.EVIDENCE/(PREFIX+'backend.json')),'--serve'],
                start_new_session=True,stdin=subprocess.DEVNULL)
            deadline=time.monotonic()+15
            while time.monotonic()<deadline and proc.poll() is None:
                if ports(proc):ready=True;break
                time.sleep(.25)
            need(ready,'LISTENER_NOT_READY')
            public(dict(result='FINITE_PI3_OPERATOR_LISTENER_READY',maximum_seconds=BACKEND_SECONDS,
                        address='192.168.100.252',port=18443,observation_enabled=False,updates_enabled=False))
            reason=wait_tty(BACKEND_SECONDS,'Leave PI3 running. After PI5 restores HA, type DONE here.',proc)
        except (Exception,KeyboardInterrupt) as e:failure=code(e)
        finally:
            if proc is not None:close_child(proc)
        STAGE='POST_SESSION_EVIDENCE'
        need(c.controller.observe()==c.record['before']['scheduler'],'DISABLED_BOUNDARY_NOT_RESTORED')
        after,raw=p.capture(h,ev,c.controller);p.write_capture(t,c.evidence,PREFIX+'after',p.canonical(raw))
        current=c.store.load_store();new_backups=set(c.store.backup_dir.glob('assets-*.json'))-initial
        receipts=[];primary='NOT_EXECUTED';verify_error=None
        try:
            need(c.store.durability_pair_confirmed(current),'SESSION_DURABILITY_NOT_CONFIRMED')
            need(c.store.read_bytes(p.HOME/p.ENGINE)==engine and not any((p.HOME/p.OBS).iterdir()),'ENGINE_OR_OBSERVATION_MUTATED')
            receipts=check_created(c.store,prior,current,new_backups,allowed,digest(trust['issuer']),digest(actor))
            primary='TWO_EXPLICIT_HA_CREATIONS_VERIFIED' if len(receipts)==2 else 'BOUNDED_CREATION_INCOMPLETE'
        except Exception as e:verify_error=code(e);primary='PRIMARY_SESSION_REVIEW_REQUIRED'
        # No pathname exemption for legacy activity. Exact newly authorized
        # stores/backups/parent differences are nominated only, not accepted.
        differences=p.compare(ev,before,after,c.backup)
        keys={sha(canonical(k)):k for k in set(before._objects)|set(after._objects)}
        owned={('producer_state',str(p.HOME/f)) for f in (p.STORE,p.STATUS,p.MARKER,'state/inventory')}
        owned|={('historical_journals',str(f)) for f in new_backups}
        owned.add(('historical_journals',str(c.store.backup_dir)))
        for row in differences:
            row['allowed']=False
            row['session_candidate']=keys[row['object_sha256']] in owned
        report=dict(result=primary,listener_ready=ready,stop_reason=reason,error=failure,verification_error=verify_error,
            before={'sha256':before.digest,'started_at':before.started_at,'ended_at':before.ended_at},
            after={'sha256':after.digest,'started_at':after.started_at,'ended_at':after.ended_at},
            creation_receipts=receipts,asset_count=current['asset_count'],store_revision=current['store_revision'],
            store_sha256=sha(c.store.read_bytes(c.store.store_path)),differences=differences,
            protection_disposition='INDEPENDENT_REVIEW_REQUIRED',historical_p_gap_preserved=True,
            listener_active=False,recurring_activation=False,automatic_retry=False)
        raw=canonical(report);p.write_capture(t,c.evidence,PREFIX+'receipt',raw)
        return {k:v for k,v in report.items() if k!='differences'}|{'receipt_sha256':sha(raw),
            'difference_count':len(differences),'session_candidate_count':sum(x['session_candidate'] for x in differences)}

def ha_module():
    path=HA_TOOLKIT/'tools/pe73_completion.py'
    need(not any(x.is_symlink() for x in (path,*path.parents)),'TOOLKIT_PATH_UNSAFE')
    raw=path.read_bytes()
    c=load_module('pe74_ha_toolkit',raw,path,HA_RUNNER)
    c.toolkit(HA_MANIFEST);return c

def ha_settings(packet):
    value=copy.deepcopy(packet['ha'])
    need(set(value)=={'hioc_operator'} and set(value['hioc_operator'])=={'operator','notifications','observations'} and
         value['hioc_operator']['notifications']==value['hioc_operator']['observations']=={'enabled':False},'HA_OPERATOR_PACKET_SHAPE')
    operator=value['hioc_operator']['operator']
    need(operator['enabled'] is False and len(operator['operator_allowlist'])==1,'HA_DISABLED_OPERATOR_SCOPE')
    operator['enabled']=True
    return canonical(value['hioc_operator'])

def activated_config(before,private_name):
    need(sha(before)==HA_BEFORE and re.fullmatch(r'hioc_pe73_[0-9a-f]{16}',private_name),'HA_BASELINE_OR_PRIVATE_SCOPE')
    need(not re.search(rb'\bhioc_operator\b',before),'HA_EXISTING_OPERATOR_MENTION')
    return before+(b'' if before.endswith(b'\n') else b'\n')+(
        '\n# HIOC finite operator session v1\nhioc_operator: !include '+private_name+'/'+HA_INCLUDE+'\n').encode()

def replace_config(parent,expected,raw,temp):
    before,orig=read_at(parent,'configuration.yaml',(0,0),0o644)
    need(before==expected,'HA_CONFIGURATION_CHANGED_NO_OVERWRITE')
    new_at(parent,temp,raw,0o644)
    need(read_at(parent,'configuration.yaml',(0,0),0o644)==(before,orig),'HA_CONFIGURATION_RACE')
    os.replace(temp,'configuration.yaml',src_dir_fd=parent,dst_dir_fd=parent);os.fsync(parent)
    need(read_at(parent,'configuration.yaml',(0,0),0o644)[0]==raw,'HA_CONFIGURATION_READBACK')

def ha_cli(command):
    path=shutil.which('ha')
    need(path and Path(path).is_absolute() and command in ('check','restart'),'HA_CLI_UNAVAILABLE')
    r=subprocess.run([path,'core',command],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    need(r.returncode==0 and len(r.stdout)+len(r.stderr)<=MAX,'HA_CORE_'+command.upper()+'_FAILED')

def ha_services(b,fs,expected):
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        services=api.call({'type':'get_services'});components=api.call({'type':'get_config'})['components']
    if expected:need('hioc_operator' in components and set(services.get('hioc_operator',{}))==SERVICES,'HA_OPERATOR_SERVICES_NOT_READY')
    else:need('hioc_operator' not in components and 'hioc_operator' not in services,'HA_OPERATOR_STILL_LOADED')

def wait_ha(c,q,b,expected):
    end=time.monotonic()+120
    while time.monotonic()<end:
        try:
            _,_,_,fs=c.private(q,b,'pi5');ha_services(b,fs,expected);return
        except Exception:time.sleep(5)
    raise Stop('HA_SERVICE_STATE_NOT_CONFIRMED')

def tx_dir(create=False):
    d=os.open('/data',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        st=os.fstat(d);need(st.st_uid==0 and not st.st_mode&0o022,'DURABLE_DATA_SECURITY');no_acl(d)
        if create:os.mkdir(HA_TX.name,0o700,dir_fd=d);os.fsync(d)
        fd=os.open(HA_TX.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d)
        st=os.fstat(fd);need(st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o700,'HA_TX_SECURITY');no_acl(fd)
        return fd
    finally:os.close(d)

def restore_at(parent,tx):
    intent=json.loads(read_at(tx,'intent.json',(0,0),0o600)[0])
    need(intent['authorization']==AUTH and list(anchor(os.fstat(parent)))==intent['root_anchor'],'HA_RESTORE_ROOT_DRIFT')
    before=read_at(tx,'configuration.before',(0,0),0o600)[0]
    active=activated_config(before,intent['private_name'])
    need(sha(active)==intent['active_sha256'],'HA_RESTORE_INTENT_DRIFT')
    now=read_at(parent,'configuration.yaml',(0,0),0o644)[0]
    need(now in (before,active),'HA_EXTERNAL_CONFIGURATION_CHANGE_NO_OVERWRITE')
    if now==active:replace_config(parent,active,before,'.pe74-operator-restore-v1.tmp')
    return sha(before)

def pi5():
    global STAGE
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
    STAGE='HA_OPERATOR_BASELINE'
    c=ha_module();q,b=c.environment('pi5');files,plan,ctx,fs=c.private(q,b,'pi5')
    need(fs._core==(0,0) and fs._root in ('/config','/homeassistant'),'HA_ROOT_SCOPE')
    trust=b.TrustSide('ha',files,b.native_packet(files,files.parent+'/packet.json'),core_root=fs._root)
    with trust.context():pass
    packet=trust.read_packet();settings=ha_settings(packet)
    need(packet['backend']['bind_address']=='192.168.100.252' and packet['backend']['port']==18443 and
         packet['backend']['ha_address']=='192.168.100.251','HA_ENDPOINT_DRIFT')
    for name,path in b.d.FILES.items():need(sha(fs.read(path,0o644))==b.d.MANIFEST[name][0],'HA_PAYLOAD_DRIFT')
    ha_services(b,fs,False)
    with b.authenticated_proxy() as proxy:
        api=b.DeliveryAPI(proxy,fs,read_only=True)
        need(sha(canonical(api.call({'type':'lovelace/config','url_path':b.d.DASHBOARD})))==HA_DASHBOARD,'DASHBOARD_DRIFT')
    private_name=Path(files.parent).name
    need(not HA_TX.exists() and not os.path.lexists(Path(files.parent)/HA_INCLUDE),'HA_SESSION_ALREADY_EXISTS')
    with fs._directory('') as parent:
        before,identity=read_at(parent,'configuration.yaml',(0,0),0o644)
        active=activated_config(before,private_name)
        # Confirm live authenticated TLS route using existing client cert only,
        # not a forged operator identity or service call.
        import socket
        with trust.context() as (tls,_,__):
            with socket.create_connection(('192.168.100.252',18443),timeout=8) as raw:
                with tls.wrap_socket(raw,server_hostname='192.168.100.252') as channel:
                    b.peer_identity(channel,packet,'ha')
        need(shutil.which('ha') is not None,'HA_CLI_UNAVAILABLE')
        print('This authorizes two Home Assistant Core restarts (activation and restoration).',flush=True)
        confirm();fs._live()
        need(read_at(parent,'configuration.yaml',(0,0),0o644)==(before,identity),'HA_BASELINE_CHANGED')
        STAGE='HA_DURABLE_INTENT'
        tx=tx_dir(True);restart_attempted=False;active_confirmed=False;failure=None;restore_failure=None;restored=False;reason='NOT_STARTED';intent_saved=False
        try:
            new_at(tx,'configuration.before',before)
            new_at(tx,'intent.json',canonical(dict(authorization=AUTH,root=fs._root,root_anchor=list(anchor(os.fstat(parent))),
                private_name=private_name,active_sha256=sha(active),before_sha256=sha(before),operator_config_sha256=sha(settings))))
            intent_saved=True
            files.provision(files.parent+'/'+HA_INCLUDE,settings)
            STAGE='HA_CONFIG_CHECK_AND_RESTART'
            replace_config(parent,before,active,'.pe74-operator-activate-v1.tmp')
            ha_cli('check');restart_attempted=True;ha_cli('restart');wait_ha(c,q,b,True);active_confirmed=True
            public(dict(result='HA_OPERATOR_SERVICES_READY',maximum_ui_seconds=UI_SECONDS,observation_enabled=False,
                        notifications_enabled=False,configuration_sha256=sha(active)))
            reason=wait_tty(UI_SECONDS,'Use the HIOC Asset Editor now. Enter DONE after both confirmed saves, or STOP to restore.')
        except (Exception,KeyboardInterrupt) as e:failure=code(e)
        finally:
            STAGE='HA_PLANNED_RESTORATION'
            try:
                if intent_saved:restore_at(parent,tx)
                else:need(read_at(parent,'configuration.yaml',(0,0),0o644)[0]==before,'HA_BASELINE_CHANGED')
                if restart_attempted:ha_cli('check')
                if restart_attempted:ha_cli('restart');wait_ha(c,q,b,False)
                restored=True
            except (Exception,KeyboardInterrupt) as e:restore_failure=code(e)
            report=dict(result='HA_SESSION_RESTORED_DISABLED' if restored else 'HA_RESTORATION_REVIEW_REQUIRED',
                activation_confirmed=active_confirmed,reason=reason,error=failure,restoration_error=restore_failure,
                configuration_restored=restored,configuration_sha256=HA_BEFORE if restored else None,
                recurring_activation=False,observation_enabled=False,notifications_enabled=False,automatic_retry=False)
            try:new_at(tx,'receipt.json',canonical(report))
            finally:os.close(tx)
        return report

def pi5_restore():
    """Explicit recovery only if interrupted; no retry of activation or overwrite of drift."""
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY');confirm()
    tx=tx_dir()
    try:
        try:
            prior=json.loads(read_at(tx,'receipt.json',(0,0),0o600)[0])
        except FileNotFoundError:prior={}
        need(prior.get('configuration_restored') is not True,'HA_ALREADY_RESTORED_NO_RESTART')
        try:read_at(tx,'recovery-receipt.json',(0,0),0o600)
        except FileNotFoundError:pass
        else:raise Stop('HA_ALREADY_RECOVERED_NO_RESTART')
        intent=json.loads(read_at(tx,'intent.json',(0,0),0o600)[0]);root=intent['root']
        need(root in ('/config','/homeassistant'),'HA_RESTORE_ROOT_SCOPE')
        parent=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            no_acl(parent);value=restore_at(parent,tx)
        finally:os.close(parent)
        ha_cli('check');ha_cli('restart')
        c=ha_module();q,b=c.environment('pi5');wait_ha(c,q,b,False)
        report=dict(result='HA_EXPLICIT_RESTORATION_VERIFIED',configuration_sha256=value,recurring_activation=False)
        new_at(tx,'recovery-receipt.json',canonical(report));return report
    finally:os.close(tx)

def interrupted(_signum,_frame):raise KeyboardInterrupt

def main():
    signal.signal(signal.SIGTERM,interrupted)
    signal.signal(signal.SIGHUP,interrupted)
    try:
        need(len(sys.argv)==2 and sys.argv[1] in ('pi3','pi5','pi5-restore'),'ROLE_REQUIRED')
        public({'pi3':pi3,'pi5':pi5,'pi5-restore':pi5_restore}[sys.argv[1]]());return 0
    except (Exception,KeyboardInterrupt) as e:
        public(dict(result='STOP_OPERATOR_SESSION_REVIEW_REQUIRED',stage=STAGE,error=code(e),automatic_retry=False));return 1
if __name__=='__main__':sys.exit(main())

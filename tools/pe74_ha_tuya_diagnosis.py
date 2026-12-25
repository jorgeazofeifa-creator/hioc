#!/usr/bin/env python3
"""Read-only exact original Tuya baseline diagnosis; entity IDs stay on local terminal."""
import base64,hashlib,json,os,sys,types,urllib.request
BLOB='9a92ed6bb1120691f3f35d1f2e8166bde8e2160b'
SHA='62f03eaf38a98cbf7381c453bd1ec8cb036df19bbc34fbad39ddfbcba7d91550'
class Stop(ValueError):pass
def need(x,c):
    if not x:raise Stop(c)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module():
    url='https://api.github.com/repos/jorgeazofeifa-creator/hioc/git/blobs/'+BLOB
    req=urllib.request.Request(url,headers={'User-Agent':'HIOC-PE74-HA-Health-Review','Accept':'application/vnd.github+json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=30) as r:
        need(r.geturl()==url,'SOURCE_URL_DRIFT');value=json.loads(r.read(2000001))
    need(value['sha']==BLOB and value['encoding']=='base64','SOURCE_BLOB_DRIFT')
    raw=base64.b64decode(value['content'].replace('\n',''),validate=True)
    need(len(raw)<=1048576 and sha(raw)==SHA,'SOURCE_SHA_DRIFT')
    m=types.ModuleType('open_episode_ha');m.__file__='pe74_open_episode_ha.py';sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def local_missing(registry,states,baseline,projection):
    missing=set(baseline['available'])-set(projection['available'])
    ids={r['ei'] for r in registry['entities'] if type(r) is dict and r.get('pl')=='tuya'}
    state_map={r['entity_id']:r['state'] for r in states if type(r) is dict and r.get('entity_id') in ids}
    return [(key,state_map.get(key,'missing')) for key in sorted(ids) if sha(key.encode()) in missing]

def review(m, local_emit=print):
    tx=m.tx_dir()
    try:
        raw=m.read_at(tx,'receipt.json',(0,0),0o600)[0];prior=json.loads(raw)
        intent_raw=m.read_at(tx,'intent.json',(0,0),0o600)[0];intent=json.loads(intent_raw)
        before=m.read_at(tx,'configuration.before',(0,0),0o600)[0]
        need(prior['result']=='HA_SESSION_RESTORED_DISABLED_TUYA_REVIEW_REQUIRED'
             and prior['configuration_restored'] is True and prior['operator_disabled_confirmed'] is True
             and prior['configuration_sha256']==m.HA_BEFORE and prior['restoration_error']=='HA_TUYA_RECOVERY_NOT_CONFIRMED'
             and prior['activation_confirmed'] is True and prior['reason']=='DONE'
             and intent['authorization']==m.OPEN_AUTH and intent['before_sha256']==sha(before)==m.HA_BEFORE
             and m.health_summary(intent['tuya_baseline'])==prior['tuya_baseline'],'PRIOR_RECEIPT_DRIFT')
    finally:os.close(tx)
    need(sha(raw)=='50c075612581d87feac78bfd45961ad33fa3e8bfc5650c3a1e37545d0af0fc97','PRIOR_RECEIPT_SHA_DRIFT')
    baseline=intent['tuya_baseline']
    original=m.tuya_projection
    local_rows=[]
    def capture(registry,states,loaded):
        projection=original(registry,states,loaded)
        local_rows.extend(local_missing(registry,states,baseline,projection))
        return projection
    m.tuya_projection=capture
    c=m.ha_module();q,b=c.environment('pi5');_,_,_,fs=c.private(q,b,'pi5')
    need(fs._root==intent['root'],'HA_ROOT_DRIFT')
    with fs._directory('') as parent:
        first=m.read_at(parent,'configuration.yaml',(0,0),0o644)
        need(first[0]==before and list(m.anchor(os.fstat(parent)))==intent['root_anchor'],'CONFIGURATION_NOT_RESTORED')
        report,projection=m.operator_snapshot(b,fs,False,baseline)
        need(m.read_at(parent,'configuration.yaml',(0,0),0o644)==first,'CONFIGURATION_CHANGED')
    if projection is not None:
        missing=set(baseline['available'])-set(projection['available'])
        local_emit('LOCAL ONLY — do not paste the entity list into chat or GitHub:')
        for key,state in local_rows:
            local_emit(key+' : '+(state if state in ('unknown','unavailable','missing') else 'present'))
        local_emit('Identified locally: '+str(len(local_rows))+' / '+str(len(missing)))
    recovered=bool(report['core_ready'] and report['operator_confirmed'] and report['tuya_health'] and report['tuya_health']['recovered'])
    return dict(result='HA_TUYA_RECOVERY_VERIFIED' if recovered else 'HA_TUYA_RECOVERY_STILL_UNCONFIRMED',
                prior_receipt_sha256=sha(raw),configuration_sha256=m.HA_BEFORE,original_baseline=prior['tuya_baseline'],
                observation=report,production_mutated=False,restart_attempted=False,recurring_activation=False)
if __name__=='__main__':
    try:
        need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,'PI5_IDENTITY')
        print(json.dumps(review(module()),sort_keys=True,separators=(',',':')),flush=True)
    except Exception as e:
        print(json.dumps(dict(result='STOP_HA_HEALTH_REVIEW',error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,restart_attempted=False)),flush=True);raise SystemExit(1)

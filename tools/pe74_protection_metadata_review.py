#!/usr/bin/env python3
"""Single read-only review of retained receipt metadata not exposed in prior summaries.
No new capture, lock acquisition, producer invocation, policy write, probes or HA access.
"""
import collections,hashlib,json,os,stat,subprocess,sys,types
from pathlib import Path
SOURCE=Path('/home/jazofv1/hioc-release-source')
PREP='ca381d08b6b8147daed0611a965e76933c88bb7b'
PREP_SHA='b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff'
SESSIONS=(
 ('operator-session-v1-','7c9fd4411a88d23934f2c83a59703aa8d9cc44a6e2d7cf77d6fd00cda27637f7',21),
 ('operator-session-v2-','263fbeab868faf92fad4b2f7eda68689f3446e9c15fadd81fc5bf3e9ea90ce0e',9),
 ('operator-session-v3-','4409955990324edffdad59beec9bb776d3ab7a31450365d52f12ea18d7d9a895',18),
 ('source-evaluation-session-v1-','5be09ab767eedb91773716dfdf72210196b2b0da5e00bcd261676d0950b3b888',5),
 ('source-evaluation-session-v2-','de0b1b4a92552c4a3627803ce1d2e235be25eaeb8940d4014b69a5425d9451fc',1),
 ('source-evaluation-session-v3-','54bc6f6d5101dacbbcc837b37b1dad9bfa0c1e0216ca85ff6f2eaf109da75e1a',14),
 ('source-recovery-session-v1-','28c7c18fb4022c2c61bdc97d5ab3a3c1901a097fe161f725ebdf657a07c4053a',11),
 ('policy-transitions-v1-','0b2ce3388e0cec08afcc8e40c6eef68e1e3338fca3c4c1091a801f55b6f96a31',10),
 ('policy-transitions-v2-','5d89dc9f35f1b99c4935a06995107f13fdb94530ccc47c0a9e990bcf7970a735',19),
 ('policy-transitions-v4-','939b10885cb69f45ceed7e53adab4bd464443d2f79e120fe1db335db7116426c',31),
 ('policy-transitions-v5-','da3b392f53b265ae6d2600416a2e33f9e8fa190791e3ad296b6ed6f5eea009e1',22),
 ('open-episode-v1-','a46d6772d55a12582d21e75e943b2286941e9abdb61906f639457b5470587fa5',28),
)
CONT='a35b571c74d5bafcdff860fecefa8fa74c991407927f0fc6cd88d9372857942c'
ASSET='2419d827d65a33d30c8112dcc49d4a02d383d6fbc78a65c3a06abd43a7592849'
INCIDENT='7648baa313f5f892632778b74eefaec99a7b7e6c6dbfb5c6917764c6f18f3399'
OBS='a83c88a5be0c63f9d950fffa6d9406b33505f676bb1d89039d3ca00e4822e7fc'
LOCKS={ASSET:'ASSET_LOCK',INCIDENT:'INCIDENT_LOCK',OBS:'OBSERVATION_LOCK'}
FIELDS=('device','inode','mode','uid','gid','links','size','mtime','ctime')
class Stop(ValueError):pass
def need(x,c):
    if not x:raise Stop(c)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def module():
    path='tools/pe74_bounded_prepare.py'
    raw=subprocess.check_output(['/usr/bin/git','--no-replace-objects','show',PREP+':'+path],cwd=SOURCE,timeout=20)
    need(sha(raw)==PREP_SHA,'PREPARATION_SOURCE_DRIFT')
    m=types.ModuleType('pe74_metadata_preparation');m.__file__=str(SOURCE/path);sys.modules[m.__name__]=m
    exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def fingerprint(obj):
    if obj is None or obj['fp'] is None:return None
    fp=obj['fp'];need(type(fp) is list and len(fp)==9 and all(type(x) is int and x>=0 for x in fp),'FINGERPRINT_SHAPE')
    return fp
def is_safe(fp):
    if fp is None:return False
    return (stat.S_ISREG(fp[2]) or stat.S_ISDIR(fp[2])) and fp[3:5] in ([1000,1000],[0,0]) and not stat.S_IMODE(fp[2])&0o022 and (stat.S_ISDIR(fp[2]) or fp[5]==1)
def summary(fp):
    if fp is None:return None
    return dict(kind='file' if stat.S_ISREG(fp[2]) else 'directory' if stat.S_ISDIR(fp[2]) else 'other',mode=oct(stat.S_IMODE(fp[2])),uid=fp[3],gid=fp[4],links=fp[5])
def classify(row):
    a,b=(fingerprint(row[k]) for k in ('before','after'))
    key=row['object_sha256'];need(type(key) is str and len(key)==64,'OBJECT_ID')
    fields=[f for f,i in zip(FIELDS,range(9)) if a is not None and b is not None and a[i]!=b[i]]
    tightening=bool(key in (ASSET,INCIDENT) and a and b and is_safe(a) and is_safe(b)
       and a[:2]==b[:2] and a[3:7]==b[3:7] and a[3:5]==[1000,1000]
       and stat.S_ISREG(a[2]) and stat.S_ISREG(b[2]) and stat.S_IMODE(a[2])==0o644 and stat.S_IMODE(b[2])==0o600)
    if not is_safe(b):disposition='ABSENT_OR_UNSAFE_AFTER'
    elif a is None:disposition='NEW_OBJECT_METADATA_ONLY'
    elif not is_safe(a):disposition='UNSAFE_BEFORE'
    elif tightening:disposition='EXACT_LOCK_MODE_TIGHTENING_METADATA'
    elif a[0]!=b[0] or a[2:5]!=b[2:5] or a[5]!=b[5] and stat.S_ISREG(b[2]) or stat.S_ISDIR(b[2]) and a[1]!=b[1]:disposition='SECURITY_OR_IDENTITY_DELTA'
    elif key in LOCKS and a[1]!=b[1]:disposition='LOCK_INODE_DELTA'
    else:disposition='METADATA_COMPATIBLE_NOT_WRITER_PROOF'
    return dict(object_sha256=key,category=row['category'],lock=LOCKS.get(key),candidate=row.get('session_candidate'),allowed_as_recorded=row['allowed'],
      changed_fields=fields,before=summary(a),after=summary(b),classification=disposition)
def verify_receipt(raw,expected,count=None):
    need(sha(raw)==expected,'RECEIPT_HASH_DRIFT')
    d=json.loads(raw);need(canonical(d)==raw,'RECEIPT_CANONICAL_DRIFT')
    if count is not None:need(len(d['differences'])==count,'RECEIPT_DIFFERENCE_COUNT')
    return d
def review(read_multi,read_cont):
    rows=[];session_reports=[]
    for label,expected,count in SESSIONS:
        d=verify_receipt(read_multi(label+'receipt'),expected,count)
        findings=[classify(x) for x in d['differences']]
        need(len({x['object_sha256'] for x in findings})==count,'DUPLICATE_OBJECT')
        rows.extend(dict(x,session=label) for x in findings)
        session_reports.append(dict(session=label,receipt_sha256=expected,count=count))
    need(len(rows)==189,'TOTAL_COUNT')
    prior=verify_receipt(read_cont(),CONT,9)
    need(len(prior['historical_unadjudicated'])==25 and len(prior['fresh_unadjudicated'])==3,'PREPARATION_COUNT_DRIFT')
    preparation=[dict(classify(x),session=label) for label,field in (('preparation-fresh','differences'),('preparation-historical','historical_differences')) for x in prior[field]]
    def exceptional(x):return x['classification'] in ('ABSENT_OR_UNSAFE_AFTER','UNSAFE_BEFORE','SECURITY_OR_IDENTITY_DELTA','LOCK_INODE_DELTA')
    locks=[x for x in rows+preparation if x['lock'] is not None]
    for label in ('source-evaluation-session-v1-','policy-transitions-v2-'):
        need(sum(x['session']==label and x['lock']=='INCIDENT_LOCK' for x in locks)==1,'TARGET_LOCK_EVIDENCE_MISSING')
    return dict(result='RETAINED_PROTECTION_METADATA_REVIEWED',session_receipts=session_reports,post_preparation_difference_count=len(rows),
       classifications=dict(collections.Counter(x['classification'] for x in rows)),preparation_classifications=dict(collections.Counter(x['classification'] for x in preparation)),
       preparation_original_gap='INSUFFICIENT_EVIDENCE',lock_findings=locks,exceptional_findings=[x for x in rows+preparation if exceptional(x) and x['lock'] is None],
       writer_attribution_inferred=False,protected_acceptance=False,production_mutated=False,recurring_activation=False)
def main():
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    p=module();t=p.source_module(p.TRUST_COMMIT,'tools/pe74_source_trust.py',p.TRUST_SHA)
    c=t.completion(t.USER);_,b=c.environment('pi3')
    e=b.PrivateFiles(str(p.EVIDENCE),(1000,1000))
    return review(lambda n:p.read_capture(t,e,n),lambda:t.read(e,'continuation-receipt.json'))
if __name__=='__main__':
    try:print(canonical(main()).decode(),flush=True)
    except Exception as e:
        print(canonical(dict(result='STOP_RETAINED_PROTECTION_METADATA_REVIEW',error=str(e) if isinstance(e,Stop) else type(e).__name__,production_mutated=False,recurring_activation=False)).decode(),flush=True);raise SystemExit(1)

#!/usr/bin/env python3
"""Resolve only the retained active projection exception; no production writes."""
import ast
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path

PRIOR='7703b6ef621493b131b2bdbf6ef371589ca5a72d'
REVIEW_SHA='a5e96e942aa2b2873e781246d597d5c63e5f138e0047b3b1270fd1138a39ef90'
REVIEW_RESULT='0e07d6609d0ffc2ea97dd0f36d0f8d6c823d4e5868b5a725afb0d43d20bdf52e'
ENGINE_REF='86dcc06d9eed6ad0d6d70cbc174c46ac7d8089d7'
ENGINE_SHA='b28b5ce968570617b359e9996830b4de96220da856873b014e30ff71238b2007'
BASE='1ab492edc5d0ae96b4423a8f59b64dc74dbd9431'
SOURCE=Path('/home/jazofv1/hioc-release-source')
ROOT=Path('/home/jazofv1/hioc')
ENGINE='pi4/bin/hioc-incident-engine-v2.py'
OBJECT='45020733c4fda494e67a71cb7c927c8fbb2b30873894e6abf8f425236283c77a'

def need(ok,reason):
    if not ok: raise ValueError(reason)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def check_pair(a,b):
    need(a is not None and b is not None,'MISSING_RETAINED_FINGERPRINT')
    need(stat.S_ISREG(a[2]) and stat.S_ISREG(b[2]),'NOT_REGULAR')
    need(a[0]==b[0] and a[1]!=b[1] and a[3:5]==b[3:5]==(1000,1000) and a[5]==b[5]==1,'OBJECT_IDENTITY_OR_OWNERSHIP')
    need(stat.S_IMODE(a[2])==0o644 and stat.S_IMODE(b[2])==0o600,'UNEXPECTED_MODE_TRANSITION')
    need(a[6]>0 and b[6]>0 and a[6]!=b[6] and b[7]>a[7] and b[8]>a[8],'UNEXPECTED_SIZE_OR_TIME')
    return {'before_mode':oct(stat.S_IMODE(a[2])), 'after_mode':oct(stat.S_IMODE(b[2])), 'inode_replaced':True, 'same_owner_and_device':True}

def prove_writer(raw):
    need(sha(raw)==ENGINE_SHA,'ENGINE_SOURCE_DRIFT')
    tree=ast.parse(raw)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='save_active_projection']
    need(len(nodes)==1,'WRITER_NOT_UNIQUE')
    with tempfile.TemporaryDirectory(prefix='hioc-pe75-projection-proof-') as temp:
        root=Path(temp); path=root/'active.json'
        path.write_text('{"status":"none"}');path.chmod(0o644)
        before=path.stat()
        namespace=dict(os=os, json=json, tempfile=tempfile, Path=Path, STATE_DIR=root, ACTIVE_FILE=path)
        exec(compile(ast.Module(body=nodes,type_ignores=[]),ENGINE,'exec'),namespace)
        expected={'status':'active','projection_probe':True}
        namespace['save_active_projection'](expected)
        after=path.stat()
        need(before.st_ino!=after.st_ino and stat.S_IMODE(after.st_mode)==0o600 and after.st_nlink==1 and before.st_uid==after.st_uid and before.st_gid==after.st_gid and json.loads(path.read_bytes())==expected and list(root.iterdir())==[path],'ISOLATED_WRITER_MISMATCH')

def main():
    import subprocess, types, sys
    def git(*args):
        return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=SOURCE,timeout=25)
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,'PI3_IDENTITY')
    need(git('rev-parse','HEAD').strip().decode()==BASE and git('branch','--show-current').strip()==b'main' and not git('status','--porcelain'),'SOURCE_BASELINE')
    raw=git('show',PRIOR+':tools/pe75_natural_cycle_review.py')
    need(sha(raw)==REVIEW_SHA,'PRIOR_REVIEW_SOURCE_DRIFT')
    h=types.ModuleType('pe75_review_retained');sys.modules[h.__name__]=h
    exec(compile(raw,'pe75_natural_cycle_review.py','exec'),h.__dict__)
    q=h.load(h.RELEASE,'tools/pe75_recurring_qualification.py',h.RUNNER)
    p=h.load(BASE,'tools/pe74_bounded_prepare.py','b07de50a060cf668fe70c3e3ca177b6bd325dafd7c45acb22a6afb37557ec0ff')
    ev=p.source_module(p.BASE,p.EVIDENCE_TOOL,p.EVIDENCE_SHA)
    q.directory()
    receipt_raw=q.read(q.CONTROL/'receipt.json');r=json.loads(receipt_raw)
    need(sha(receipt_raw)==h.RECEIPT and r['before_capture_sha256']==h.BEFORE and r['after_capture_sha256']==h.AFTER and r['completed_cycles']==3 and r['cron_restored'] and not r['notifications'],'RETAINED_RECEIPT_DRIFT')
    a=h.retained_capture(q.read,'before',h.BEFORE,ev);b=h.retained_capture(q.read,'after',h.AFTER,ev)
    key=('producer_state',str(ROOT/'state/incidents/active.json'))
    need(sha(h.canonical(key))==OBJECT,'OBJECT_PATH_BINDING')
    ap=a._objects.get(key);bp=b._objects.get(key)
    need(ap is not None and bp is not None,'CAPTURE_OBJECT_ABSENT')
    pair=check_pair(ap.fp,bp.fp)
    finding=h.classify(key,ap,bp,ev)
    need(finding['disposition']=='UNADJUDICATED_EXCEPTION' and finding['changed_fields']==['inode','mode','size','mtime','ctime'],'PRIOR_EXCEPTION_MISMATCH')
    raw=git('show',ENGINE_REF+':'+ENGINE)
    live=ROOT/ENGINE
    need(not any(x.is_symlink() for x in (live,*live.parents)) and live.is_file() and sha(live.read_bytes())==ENGINE_SHA,'INSTALLED_ENGINE_DRIFT')
    prove_writer(raw)
    need(q.cron()==q.read(q.CONTROL/'cron.before') and not os.path.lexists(q.CONFIG) and not os.path.lexists(q.CONTROL/'activation.json') and q.port_clear(),'CURRENT_DISABLED_SCOPE')
    return dict(result='PE75_ACTIVE_PROJECTION_MODE_CORROBORATED',prior_review_sha256=REVIEW_RESULT,receipt_sha256=h.RECEIPT,object_sha256=OBJECT,artifact='state/incidents/active.json',engine_sha256=ENGINE_SHA,**pair,isolated_exact_writer_pass=True,metadata_exception_explained=True,exclusive_writer_proven=False,protected_acceptance=False,production_mutated=False,recurring_activation=False,notifications=False)

if __name__=='__main__':
    try:
        result=main()
        print(json.dumps(result|{'review_sha256':sha(json.dumps(result,sort_keys=True,separators=(',',':')).encode())},sort_keys=True))
    except Exception as exc:
        print(json.dumps(dict(result='STOP_ACTIVE_PROJECTION_REVIEW',error=str(exc) if type(exc) is ValueError else type(exc).__name__,production_mutated=False,recurring_activation=False)))
        raise SystemExit(1)

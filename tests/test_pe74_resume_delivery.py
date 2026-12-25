"""Temporary filesystem only: successor journal, preservation, interruption."""
import contextlib
import errno
import importlib.util
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
m=load('resume_delivery','tools/pe74_resume_delivery.py')
f=load('resume_nativefs','tools/hioc-pe73-pi3-delivery.py')

@contextlib.contextmanager
def lock(*args):
    yield lambda:None

@unittest.skipUnless(os.name=='posix' and os.getuid()==1000,'UID-1000 native filesystem fixture')
class DeliveryTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(dir=Path.home());self.addCleanup(temp.cleanup)
        self.root=Path(temp.name);self.root.chmod(0o700)
        old_get=os.getxattr
        def acl(fd,name,*args,**kw):
            try:return old_get(fd,name,*args,**kw)
            except OSError as e:
                if e.errno==errno.EOPNOTSUPP and name.startswith('system.posix_acl_'):raise OSError(errno.ENODATA,'fixture absent ACL') from None
                raise
        p=patch.object(f.os,'getxattr',acl);p.start();self.addCleanup(p.stop)
        self.fs=f.NativeFS(self.root)
        self.old={k:b'old '+k.encode() for k in m.FILES};self.new={k:b'new '+k.encode() for k in m.FILES}
        self.states={k:b'protected '+k.encode() for k in m.STATE}
        for k,raw in self.states.items():self.write(k,raw,0o600)
        self.write('state/inventory/assets_status.json',b'status',0o600)
        self.write('state/inventory/assets_transaction_status.json',b'marker',0o600)
        (self.root/'config').mkdir(mode=0o700)
        self.write('backups/pe74-source-delivery-v1/journal.json',b'old journal',0o600)
        changes={k:(row[0],m.sha(self.old[k]),m.sha(self.new[k])) for k,row in m.FILES.items()}
        p=patch.multiple(m,FILES=changes,STATE={k:m.sha(v) for k,v in self.states.items()},OLD_JOURNAL=m.sha(b'old journal'))
        p.start();self.addCleanup(p.stop)
        p=patch.object(f,'TX',m.TX);p.start();self.addCleanup(p.stop)
        for k,(mode,_,_) in m.FILES.items():self.write(k,self.old[k],mode)
        class Controller:
            def snapshot(inner):return {k:self.fs.snapshot(k,row[0]) for k,row in m.FILES.items()}
        c=Controller();self.c=m.Delivery(self.fs,c,dict(runtime=c.snapshot(),scheduler='same',dependencies={}),
                         self.new,lambda:'same',lambda:{},locks=lock)
    def write(self,path,raw,mode):
        p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);p.write_bytes(raw);p.chmod(mode)
    def test_success_and_no_retry(self):
        r=self.c.deliver(lock);self.assertEqual(r['installed'],2);self.assertTrue(r['protected_state_unchanged'])
        self.assertEqual(self.c.verify(),r)
        for k,v in self.states.items():self.assertEqual((self.root/k).read_bytes(),v)
        with self.assertRaisesRegex(m.Stop,'TRANSACTION_EXISTS_NO_RETRY'):self.c.deliver(lock)
    def test_protected_drift_before_any_write(self):
        self.write(next(iter(self.states)),b'changed',0o600)
        with self.assertRaisesRegex(m.Stop,'STATE_BASELINE_DRIFT'):self.c.deliver(lock)
        self.assertFalse((self.root/m.TX).exists())
    def test_publish_interruption_is_not_pass_or_retry(self):
        original=self.fs.publish
        def publish(*args):
            original(*args);raise OSError('injected after publication')
        with patch.object(self.fs,'publish',publish),self.assertRaises(OSError):self.c.deliver(lock)
        import json
        j=json.loads((self.root/m.TX/'journal.json').read_bytes())
        self.assertEqual(j['state'],'INSTALLING');self.assertIsNotNone(j['pending'])
        with self.assertRaisesRegex(m.Stop,'JOURNAL_NOT_CONFIRMED'):self.c.verify()
        with self.assertRaisesRegex(m.Stop,'TRANSACTION_EXISTS_NO_RETRY'):self.c.deliver(lock)
if __name__=='__main__':unittest.main()

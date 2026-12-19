"""Bounded PE-7.4 disabled delivery using the accepted real filesystem primitives."""
import importlib.util
from pathlib import Path
import json
import errno
import os
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

m=module('pe74_delivery',ROOT/'tools/pe74_source_delivery.py')
f=module('accepted_nativefs',ROOT/'tools/hioc-pe73-pi3-delivery.py')
f.TX=m.TX


def historical_inventory_bytes():
    raw=(ROOT/'pi4/lib/hioc/inventory.py').read_bytes()
    assert m.sha(raw)=='4dad543d46c62a3335776d239f983082574361979200379990cf6c2ddfa3fb7e'
    lines=(b'from .core.compatibility import lease_observation\n',
           b'        inventory["_compatibility"] = {"pihole_leases": lease_observation([source.status for source in dhcp_snapshot])}\n')
    for line in lines:
        assert raw.count(line)==1
        raw=raw.replace(line,b'',1)
    assert m.sha(raw)=='df1dc4e2de7d8d77b54acdcb3f340281ead6cc03d74a73ad59b2864b03564503'
    return raw


class HistoricalIdentityTests(unittest.TestCase):
    def test_exact_documented_variant_and_owner_api(self):
        import ast
        current=ast.parse((ROOT/'pi4/lib/hioc/inventory.py').read_bytes())
        historic=ast.parse(historical_inventory_bytes())
        def definitions(tree):
            wanted={'normalize_mac','stable_device_id'}
            rows={node.name:ast.dump(node,include_attributes=False) for node in tree.body
                  if isinstance(node,ast.FunctionDef) and node.name in wanted}
            rows.update({'MAC_RE':ast.dump(node,include_attributes=False) for node in tree.body
                         if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MAC_RE' for t in node.targets)})
            return rows
        self.assertEqual(set(definitions(current)),{'MAC_RE','normalize_mac','stable_device_id'})
        self.assertEqual(definitions(current),definitions(historic))



@unittest.skipUnless(os.name=='posix' and os.getuid()==1000,'Accepted native UID-1000 filesystem fixture')
class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=Path.home());self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.root.chmod(0o700)
        self.fs=f.NativeFS(self.root)
        # Cloud filesystem lacks POSIX ACL xattrs even at /. Simulate the
        # known absent-ACL response only in this isolated transaction fixture;
        # the accepted production primitive remains strict.
        actual=os.getxattr
        def synthetic_acl(fd,name,*a,**k):
            try:return actual(fd,name,*a,**k)
            except OSError as e:
                if e.errno==errno.EOPNOTSUPP and name in ('system.posix_acl_access','system.posix_acl_default'):
                    raise OSError(errno.ENODATA,'fixture: absent ACL') from None
                raise
        acl=patch.object(f.os,'getxattr',synthetic_acl);acl.start();self.addCleanup(acl.stop)
        for path in ('backups','pi4/bin','pi4/lib/hioc','state/inventory','state/incidents','config'):
            (self.root/path).mkdir(parents=True,exist_ok=True,mode=0o700)
        self.write('backups/.pe73-delivery.lock',b'',0o600)
        self.write(m.PROTECTED[0],json.dumps(dict(schema_version='1.0',asset_count=0,assets={})).encode(),0o600)
        self.old={e['path']:b'old '+e['path'].encode() for e in m.BASELINE}
        self.payload={e['path']:b'new '+e['path'].encode() for e in m.DELTA}
        self.baseline=[dict(e,sha256=m.sha(self.old[e['path']])) for e in m.BASELINE]
        self.delta=[dict(e,sha256=m.sha(self.payload[e['path']])) for e in m.DELTA]
        self.deps=[dict(e,sha256=m.sha(e['path'].encode())) for e in m.DEPENDENCIES]
        for e in self.baseline:self.write(e['path'],self.old[e['path']],e['mode'])
        for e in self.deps:self.write(e['path'],e['path'].encode(),0o600)
        self.scope=patch.multiple(m,BASELINE=self.baseline,DELTA=self.delta,DEPENDENCIES=self.deps)
        self.scope.start();self.addCleanup(self.scope.stop)
        self.scheduler='unchanged'
        self.d=m.Delivery(self.fs,self.payload,observe=lambda:self.scheduler)

    def write(self,path,raw,mode):
        p=self.root/path;p.write_bytes(raw);p.chmod(mode)
    def test_delivery_and_read_only_verify_and_explicit_rollback(self):
        before=self.d.initial();self.assertFalse(self.fs.transaction_present())
        receipt=self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertEqual((receipt['result'],receipt['installed']),('DELIVERED_DISABLED',7))
        self.assertEqual(self.d.verify(),receipt)
        self.assertEqual(self.d.private_snapshot(),before['protected'])
        for p,v in self.payload.items():self.assertEqual((self.root/p).read_bytes(),v)
        out=self.d.rollback('PE74_DISABLED_SOURCE_ROLLBACK_APPROVED')
        self.assertEqual((out['result'],out['restored']),('ROLLED_BACK',7))
        for p,v in self.old.items():self.assertEqual((self.root/p).read_bytes(),v)
        for e in self.delta:
            if not e['replace']:self.assertFalse((self.root/e['path']).exists())
        self.assertEqual(self.d.private_snapshot(),before['protected'])
        with self.assertRaises(m.Stop):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
    def test_wrong_authority_drift_collision_and_dependency_fail_before_transaction(self):
        with self.assertRaises(m.Stop):self.d.deliver('unapproved')
        self.assertFalse(self.fs.transaction_present())
        p=self.baseline[0]['path'];self.write(p,b'drift',self.baseline[0]['mode'])
        with self.assertRaises(m.Stop):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertFalse(self.fs.transaction_present());self.write(p,self.old[p],self.baseline[0]['mode'])
        e=next(e for e in self.delta if not e['replace']);p=e['path'];self.write(p,b'collision',e['mode'])
        with self.assertRaises(m.Stop):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertFalse(self.fs.transaction_present());(self.root/p).unlink()
        p=self.deps[0]['path'];self.write(p,b'dependency drift',0o600)
        with self.assertRaises(m.Stop):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertFalse(self.fs.transaction_present())
    def test_exact_historical_dependency_preserved_and_unknown_drift_reported(self):
        path='pi4/lib/hioc/inventory.py'
        raw=historical_inventory_bytes()
        self.write(path,raw,0o600)
        before=self.d.initial()['dependencies'][path]
        self.assertEqual(before['sha256'],m.sha(raw))
        report=m.dependency_bindings(self.d.initial()['dependencies'])
        self.assertEqual(next(r for r in report if r['path']==path)['binding'],'PE63_PRESERVED_INVENTORY_EXACT')
        self.write(path,raw+b'# unknown extra change\n',0o600)
        with self.assertRaises(m.DependencyDrift) as err:
            self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertEqual(len(err.exception.bindings),4)
        self.assertEqual(next(r for r in err.exception.bindings if r['path']==path)['binding'],'MISMATCH')
        self.assertFalse(self.fs.transaction_present())
        self.write(path,raw,0o600)
        before=self.d.initial()['dependencies'][path]
        result=self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertEqual(result['installed'],7)
        self.assertEqual(self.d.dependency_snapshot()[path],before)
        self.assertEqual(self.d.verify(),result)

    def test_uncertain_publish_preserves_pending_and_no_retry(self):
        def failure(stage):
            if stage=='after_publish':raise OSError('simulated interruption')
        self.d.fault=failure
        with self.assertRaises(OSError):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        record=self.d.load();self.assertEqual(record['pending'],self.delta[0]['path'])
        self.assertTrue((self.root/self.delta[0]['path']).exists())
        for call in (lambda:self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED'),self.d.verify,
                     lambda:self.d.rollback('PE74_DISABLED_SOURCE_ROLLBACK_APPROVED')):
            with self.assertRaises(m.Stop):call()
    def test_protected_change_blocks_verify_or_rollback(self):
        self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.write(m.PROTECTED[0],b'changed',0o600)
        with self.assertRaises(m.Stop):self.d.verify()
        with self.assertRaises(m.Stop):self.d.rollback('PE74_DISABLED_SOURCE_ROLLBACK_APPROVED')
    def test_acl_unavailable_fails_closed(self):
        with patch.object(f.os,'getxattr',side_effect=OSError(errno.EOPNOTSUPP,'ACL unavailable')):
            with self.assertRaisesRegex(f.Failure,'ACL_NOT_ESTABLISHED'):
                self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertFalse(self.fs.transaction_present())
    def test_busy_or_absent_shared_mutex_no_transaction(self):
        with m.common_mutex(self.fs):
            with self.assertRaises(BlockingIOError):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertFalse(self.fs.transaction_present())
        (self.root/'backups/.pe73-delivery.lock').unlink()
        with self.assertRaises(FileNotFoundError):self.d.deliver('PE74_DISABLED_SOURCE_DELIVERY_APPROVED')
        self.assertFalse(self.fs.transaction_present())

if __name__=='__main__':unittest.main()

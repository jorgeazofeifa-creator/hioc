import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from hioc.assets import AssetLock, AssetLockTimeout

spec=importlib.util.spec_from_file_location('pe75_notify_v3',Path(__file__).resolve().parents[1]/'tools/pe75_notification_session_v3.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

@unittest.skipUnless(os.getuid()==os.getgid()==1000,'native PI3 owner fixture')
class AdmissionGuard(unittest.TestCase):
    def test_missing_guard_created_once_and_held(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'guard'
            def inspect():
                self.assertEqual(p.stat().st_mode&0o777,0o600)
                with self.assertRaises(AssetLockTimeout):
                    with AssetLock(p,shared=False,timeout=0):pass
                return p.stat().st_ino
            with patch.object(m,'public') as out:
                inode=m.admission_lock(p,p,inspect)
                self.assertEqual(m.admission_lock(p,p,inspect),inode)
                out.assert_called_once()
    def test_existing_guard_not_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'guard';p.touch(mode=0o600);before=p.stat()
            self.assertEqual(m.admission_lock(p,p,lambda:'ok'),'ok')
            self.assertEqual(p.stat().st_ino,before.st_ino)
            self.assertEqual(p.stat().st_ctime_ns,before.st_ctime_ns)
    def test_refuses_symlink_hardlink_wrong_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'guard';other=Path(d)/'other';other.touch(mode=0o600)
            fn=Mock()
            p.symlink_to(other)
            with self.assertRaises(m.Stop):m.admission_lock(p,p,fn)
            p.unlink();os.link(other,p)
            with self.assertRaises(m.Stop):m.admission_lock(p,p,fn)
            with self.assertRaises(m.Stop):m.admission_lock(p,other,fn)
            fn.assert_not_called()
    def test_operation_missing_file_not_retried_or_hidden(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'guard';p.touch(mode=0o600)
            op=Mock(side_effect=FileNotFoundError('unrelated'))
            with self.assertRaises(FileNotFoundError):m.admission_lock(p,p,op)
            op.assert_called_once()

import importlib.util
from pathlib import Path
import stat
from types import SimpleNamespace as NS
import unittest

spec=importlib.util.spec_from_file_location('pe74_operator_evidence_review',Path(__file__).resolve().parents[1]/'tools/pe74_operator_evidence_review.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

def item(mode=stat.S_IFREG|0o600,ino=1,uid=1000,gid=1000,links=1):
    return NS(fp=(1,ino,mode,uid,gid,links,123,200,200))

class EvidenceReview(unittest.TestCase):
    def test_atomic_regular_replacement_and_backup(self):
        self.assertTrue(r.safe_metadata(item(),item(ino=2),True))
        self.assertTrue(r.safe_metadata(None,item(),True))
        self.assertFalse(r.safe_metadata(item(),item(links=2),True))
        self.assertFalse(r.safe_metadata(item(),None,True))
    def test_unrelated_changes_are_never_a_writer_proof(self):
        self.assertTrue(r.safe_metadata(item(mode=stat.S_IFREG|0o644),item(mode=stat.S_IFREG|0o644,ino=2)))
        self.assertFalse(r.safe_metadata(item(),item(uid=0,gid=0)))
        self.assertFalse(r.safe_metadata(item(),item(mode=stat.S_IFREG|0o666)))
        self.assertFalse(r.safe_metadata(item(),item(mode=stat.S_IFLNK|0o777)))
    def test_existing_directory_boundary_is_stable(self):
        d=stat.S_IFDIR|0o755
        self.assertTrue(r.safe_metadata(item(mode=d),item(mode=d),True))
        self.assertFalse(r.safe_metadata(item(mode=d),item(mode=d,ino=2),True))
    def test_exact_creation_receipts(self):
        self.assertEqual([x['expected_availability'] for x in r.CREATIONS],[True,False])
        self.assertEqual([x['store_revision'] for x in r.CREATIONS],[2,3])
        self.assertEqual(r.SESSIONS['v3'][1:],(18,7))
if __name__=='__main__':unittest.main()

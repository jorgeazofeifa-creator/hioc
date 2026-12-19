import contextlib
import fcntl
import hashlib
import os
from pathlib import Path
import stat
import tempfile
import threading
import time
import types
import unittest
from unittest.mock import patch

from hioc.asset_policy import PolicyStore,PolicyService
from hioc.assets import serialize_store, AssetLockTimeout
from test_assets_schema import store as v1
from test_pe74_bounded_prepare import load,p,ev

c=load('pe74_continue_fixture','tools/pe74_bounded_continue.py')


class LocalFiles:
    def __init__(self,parent):self.parent=Path(parent)


class Trust:
    @staticmethod
    def read(files,name):return (files.parent/name).read_bytes()


class TestContinuation(unittest.TestCase):
    def test_migration_proof_exact_bytes_and_epoch_not_rotated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);evidence=root/'evidence';evidence.mkdir(mode=0o700)
            store=PolicyStore(root,lock_path=root/'lock')
            store.ensure_directories()
            prior=v1();raw=serialize_store(prior)
            store.store_path.write_bytes(raw);store.store_path.chmod(0o600)
            (evidence/'asset-before.json').write_bytes(raw)
            original={'historical_journals':{}}
            record={'before':{'protected':{p.STORE:{'exists':True,'sha256':hashlib.sha256(raw).hexdigest()},
                                          p.STATUS:{'exists':False},p.MARKER:{'exists':False}}}}
            current=PolicyService(store).migrate(hashlib.sha256(raw).hexdigest(),writers_stopped=True)
            with patch.object(p,'EVIDENCE',evidence):
                proof,backup=c.migration_proof(p,Trust(),LocalFiles(evidence),store,original,record)
                self.assertEqual(proof['prior_sha256'],proof['backup_sha256'])
                self.assertTrue(proof['durability_confirmed'])
                self.assertEqual(store.load_store(),current)
                self.assertEqual(len(list(store.backup_dir.glob('assets-*.json'))),1)
                bad=raw+b' '
                backup.write_bytes(bad)
                with self.assertRaises(Exception):c.migration_proof(p,Trust(),LocalFiles(evidence),store,original,record)

    def fp(self,mode=stat.S_IFREG|0o600,inode=5,mtime=1,uid=1000):
        return (1,inode,mode,uid,uid,1,30,mtime,mtime)

    def cap(self,rows):
        return types.SimpleNamespace(_objects={key:ev._Object(fp=value) for key,value in rows.items()})

    def test_elapsed_producer_change_is_unadjudicated_not_authorized(self):
        key=('producer_state',str(p.HOME/'state/inventory/inventory.json'))
        before=self.cap({key:self.fp()})
        after=self.cap({key:self.fp(inode=6,mtime=2)})
        changes,critical=c.historical_review(p,ev,before,after,p.HOME/'backups/assets/backup')
        self.assertEqual(len(changes),1)
        self.assertFalse(changes[0]['allowed'])
        self.assertEqual(critical,[])
        self.assertEqual(len(c.public_diff_ids(ev,before,after,changes)),1)
        # Mode/owner drift is not excused as normal producer activity.
        unsafe=self.cap({key:self.fp(mode=stat.S_IFREG|0o666,mtime=2)})
        self.assertEqual(len(c.historical_review(p,ev,before,unsafe,p.HOME/'backups/assets/backup')[1]),1)

    def test_fresh_continuation_may_never_remigrate_or_edit_store(self):
        key=('producer_state',str(p.HOME/p.STORE))
        before=self.cap({key:self.fp()})
        after=self.cap({key:self.fp(inode=6,mtime=2)})
        self.assertTrue(p.compare(ev,before,after,p.HOME/'backups/assets/backup')[0]['allowed'])
        self.assertFalse(c.fresh_differences(p,ev,before,after,p.HOME/'backups/assets/backup')[0]['allowed'])

    def test_critical_schedule_drift_stops(self):
        key=('schedule','/etc/crontab')
        before=self.cap({key:self.fp()});after=self.cap({key:self.fp(mtime=2)})
        self.assertEqual(len(c.historical_review(p,ev,before,after,p.HOME/'backups/assets/backup')[1]),1)

    def test_one_extended_wait_then_real_engine_initialization(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'state/incidents').mkdir(parents=True)
            lock=root/'incident.lock'
            fd=os.open(lock,os.O_RDWR|os.O_CREAT,0o600)
            fcntl.flock(fd,fcntl.LOCK_EX)
            worker=threading.Thread(target=lambda:(time.sleep(.2),fcntl.flock(fd,fcntl.LOCK_UN)))
            worker.start()
            try:
                with patch.multiple(p,HOME=root,INCIDENT_LOCK=str(lock)),patch.object(c,'WAIT_SECONDS',1):
                    engine=c.scoped_engine(p)
                    with engine.transaction():
                        c.initialize(p,engine)
                    self.assertFalse(engine.held)
                    self.assertTrue((root/p.ENGINE).is_file())
                    self.assertTrue((root/p.OBS).is_dir())
                    self.assertFalse((root/p.OBS/'observations.json').exists())
                    with engine.transaction():
                        with self.assertRaises(Exception):c.initialize(p,engine)
            finally:
                worker.join();os.close(fd)

    def test_wait_timeout_no_initialization_or_unlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'state/incidents').mkdir(parents=True)
            lock=root/'incident.lock';fd=os.open(lock,os.O_RDWR|os.O_CREAT,0o600)
            fcntl.flock(fd,fcntl.LOCK_EX);ino=lock.stat().st_ino
            try:
                with patch.multiple(p,HOME=root,INCIDENT_LOCK=str(lock)),patch.object(c,'WAIT_SECONDS',.1):
                    engine=c.scoped_engine(p)
                    with self.assertRaises(AssetLockTimeout):
                        with engine.transaction():c.initialize(p,engine)
                    self.assertFalse((root/p.ENGINE).exists())
                    self.assertEqual(lock.stat().st_ino,ino)
            finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)


if __name__=='__main__':unittest.main()

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from agentguard.admin import provision, read_tokens, snapshot
from agentguard.monitor import Store, Monitor
from agentguard import Journal
from test_durable import operation


class Operations(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        provision(self.root,"demo")
        self.file=self.root/"tokens.json"
        self.store=Store(self.root/"monitor.db")
        self.server=Monitor(self.store,None,0,token_file=self.file)
        Thread(target=self.server.serve_forever,kwargs={"poll_interval":.01},daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self,url,token=""):
        req=Request(f"http://127.0.0.1:{self.server.server_port}/"+url,
                    headers={"Authorization":"Bearer "+token})
        try:
            with urlopen(req,timeout=3) as response:
                return response.status
        except HTTPError as err:
            err.close()
            return err.code

    def test_rotate_live_and_scope(self):
        def tokens():
            return {role:key for key,(_,role) in read_tokens(self.file).items()}
        old=tokens()
        self.assertEqual(self.get("api/events",old["admin"]),200)
        provision(self.root,"demo","admin")
        new=tokens()
        self.assertEqual(self.get("api/events",old["admin"]),401)
        self.assertEqual(self.get("api/events",new["admin"]),200)
        self.assertEqual(self.get("api/events",old["ingest"]),403)
        self.assertEqual(self.get("api/events",old["read"]),200)
        with self.store.db() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM operations").fetchone()[0],2)
        with self.assertRaises(ValueError):
            provision(self.root,"other","admin")
        with self.assertRaises(FileExistsError):
            provision(self.root,"demo")

    def test_readiness_and_fail_closed(self):
        self.assertEqual(self.get("ready"),200)
        key=next(iter(read_tokens(self.file)))
        self.file.chmod(0o644)
        self.assertEqual(self.get("ready"),503)
        self.assertNotEqual(self.get("api/events",key),200)
        self.assertEqual(self.get("health"),200)

    def test_monitor_backup_and_migration(self):
        backup=self.root/"copy"
        restored=self.root/"restored.db"
        self.store.change("demo","test",dict(action="save",source='{"version":1,"tools":{"x":{"access":"read"}}}'))
        snapshot(self.root/"monitor.db",backup)
        snapshot(backup,restored)
        with self.assertRaises(FileExistsError):
            snapshot(backup,restored)
        with closing(sqlite3.connect(restored)) as db:
            db.execute("DROP TABLE operations")
            db.execute("PRAGMA user_version=0")
        self.assertEqual(Store(restored).management("demo"),self.store.management("demo"))
        with closing(sqlite3.connect(restored)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],1)
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(ValueError):
            Store(restored)

    def test_journal_restore(self):
        old=self.root/"journal"
        Journal(old,"lab",initialize=True)
        record=operation(old).run()
        restored=self.root/"restored"
        snapshot(old,restored)
        self.assertEqual(operation(restored).run(),record)
        self.assertFalse(restored.with_suffix(".effects").exists())
        with self.assertRaises(ValueError):
            Store(old)

    def test_missing_database_cannot_rotate_or_restart(self):
        database = self.root/"monitor.db"
        before = read_tokens(self.file)
        database.rename(self.root/"offline")
        with self.assertRaises(FileNotFoundError):
            provision(self.root,"demo","admin")
        with self.assertRaises(FileNotFoundError):
            Store(database, require_existing=True)
        self.assertEqual(read_tokens(self.file),before)
        self.assertFalse(database.exists())

    def test_missing_tokens_cannot_reinitialize_over_data(self):
        self.file.unlink()
        with self.assertRaises(FileExistsError):
            provision(self.root,"other")
        self.assertFalse(self.file.exists())

    def test_replaced_store_requires_explicit_restart(self):
        database = self.root/"monitor.db"
        store = Store(database,require_existing=True)
        database.rename(self.root/"offline")
        snapshot(self.root/"offline",database)
        with self.assertRaises(OSError):
            store.query("demo",{})
        self.assertEqual(Store(database,require_existing=True).query("demo",{}),[])

    def test_private_storage_requirements(self):
        database = self.root/"monitor.db"
        database.chmod(0o644)
        with self.assertRaises(PermissionError):
            Store(database,require_existing=True)
        database.chmod(0o600)
        alias = self.root/"alias"
        alias.symlink_to(database)
        with self.assertRaises(PermissionError):
            Store(alias,require_existing=True)
        empty = self.root/"empty"
        empty.touch(mode=0o600)
        with self.assertRaises(ValueError):
            Store(empty,require_existing=True)

    def test_background_prune_and_health_never_recreate_missing_store(self):
        database = self.root/"monitor.db"
        database.rename(self.root/"offline")
        with self.assertRaises(OSError):
            self.store.prune()
        self.assertEqual(self.get("ready"),503)
        self.assertEqual(self.get("health"),503)
        self.assertFalse(database.exists())

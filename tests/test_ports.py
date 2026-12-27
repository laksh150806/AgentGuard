import tempfile
from pathlib import Path
import unittest
from agentguard import EventExporter, ExecutionStore, Journal, StoredAction, Telemetry, State
from test_durable import operation


class Ports(unittest.TestCase):
    def test_existing_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"store.db"
            store=Journal(path,"lab",initialize=True)
            self.assertIsInstance(store,ExecutionStore)
            action=operation(path)
            self.assertIsInstance(action,StoredAction)
            self.assertEqual(action.run().state,State.VERIFIED)

    def test_exporter(self):
        events=[]
        sink=Telemetry(events.append,{})
        self.assertIsInstance(sink.exporter,EventExporter)

from http.client import HTTPConnection
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from agentguard.monitor import Monitor,Store


class BoundaryTests(unittest.TestCase):
    def test_ambiguous_metadata(self):
        with TemporaryDirectory() as tmp, Monitor(Store(tmp+"/db"),{"a"*32:["lab","read"]},0) as service:
            Thread(target=service.serve_forever,kwargs={"poll_interval":0.01},daemon=True).start()
            try:
                for endpoint,extra,expected in [
                    ("/api/events",("Authorization","Bearer "+"b"*32),400),
                    ("/api/events?limit=5&limit=10",None,400),
                    ("/health",("Host","other.invalid"),403),
                    ("/api/events",None,200)
                ]:
                    client=HTTPConnection("127.0.0.1",service.server_port,timeout=2)
                    client.putrequest("GET",endpoint,skip_host=bool(extra and extra[0]=="Host"))
                    client.putheader("Authorization","Bearer "+"a"*32)
                    if extra:
                        client.putheader(*extra)
                    client.endheaders()
                    response=client.getresponse()
                    response.read()
                    client.close()
                    self.assertEqual(response.status,expected)
            finally:
                service.shutdown()

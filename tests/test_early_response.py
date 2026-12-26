"""Check delivery of early replies even when body bytes arrive separately."""
from email.message import Message
from http.client import HTTPConnection
from io import BytesIO
from threading import Thread
from unittest import TestCase
from unittest.mock import Mock, patch
import json

from sovia_ml.server import Handler, local_server, LIMIT


class EarlyResponse(TestCase):
    def test_early_results_on_same_backend_and_never_dispatch(self):
        scenarios = [
            ("/v1/analyze", {"Origin":"https://example.org"}, 403, "local_backend_only"),
            ("/v2/review", {"Host":"example.org"}, 403, "local_backend_only"),
            ("/v2/advise", {"Content-Type":"text/plain"}, 415, "json_required"),
            ("/unused", {}, 404, "unknown_route"),
        ]
        with local_server(0) as server, patch("sovia_ml.server.run") as dispatch:
            worker=Thread(target=server.serve_forever, args=(.02,),daemon=True)
            worker.start()
            try:
                for path,headers,status,error in scenarios:
                    with self.subTest(status=status):
                        conn=HTTPConnection(*server.server_address,timeout=5)
                        try:
                            conn.request("POST",path,body=b"{}",
                                         headers={"Content-Type":"application/json",**headers})
                            response=conn.getresponse()
                            self.assertEqual(response.status,status)
                            self.assertEqual(json.loads(response.read()),{"error":error})
                        finally:
                            conn.close()
                dispatch.assert_not_called()
            finally:
                server.shutdown()
                worker.join(2)

    @staticmethod
    def stub(size):
        handler=object.__new__(Handler)
        handler.headers=Message()
        handler.headers["Content-Length"]=str(size)
        handler.connection=Mock()
        handler.rfile=BytesIO(b"a"*3*LIMIT)
        handler.reply=Mock()
        return handler

    def test_size_limit_and_response_before_discard(self):
        h=self.stub(3*LIMIT)
        h.reply.side_effect=lambda *_:self.assertEqual(h.rfile.tell(),0)
        h.reject(413,"payload_too_large")
        h.reply.assert_called_once_with(413,{"error":"payload_too_large"})
        self.assertTrue(h.close_connection)
        self.assertEqual(h.rfile.tell(),2*LIMIT)
        small=self.stub(2)
        small.reject(403,"local_backend_only")
        self.assertEqual(small.rfile.tell(),2)

    def test_no_discard_if_framing_is_unknown(self):
        for key,value in (("Content-Length","2"),("Transfer-Encoding","chunked")):
            h=self.stub(2)
            h.headers[key]=value
            h.reject(400,"invalid_length")
            self.assertEqual(h.rfile.tell(),0)
            h.connection.settimeout.assert_not_called()

    def test_no_wait_after_total_budget_expires(self):
        h=self.stub(3*LIMIT)
        with patch("sovia_ml.server.monotonic",side_effect=[10.,10.05,10.21]):
            h.reject(413,"payload_too_large")
        self.assertEqual(h.rfile.tell(),16384)
        h.connection.settimeout.assert_called_once()

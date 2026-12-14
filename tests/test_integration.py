import tempfile
import unittest
import threading
import http.client
import json
from pathlib import Path
from local_server import make_server

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.server=make_server(0,Path(self.tmp.name)/"scans.db")
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def request(self,path,body=None,headers=None):
        con=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            con.request("POST" if body is not None else "GET",path,body=json.dumps(body) if body is not None else None,headers=headers or {"Content-Type":"application/json"})
            res=con.getresponse();data=res.read();return res.status,data
        finally:con.close()
    def test_full_workflow(self):
        for kind,content in [("url","https://example.org"),("email","Urgent! Send your password and OTP."),("message","You won a prize. Pay a processing fee and send your OTP.")]:
            status,response=self.request("/scan",{"type":kind,"content":content,"notify":True})
            self.assertEqual(status,200);self.assertNotIn(content,json.dumps(json.loads(response)))
        history=json.loads(self.request("/history")[1])["data"];analytics=json.loads(self.request("/analytics")[1])["data"]
        self.assertEqual(len(history),3);self.assertEqual(analytics["total"],3);self.assertEqual(sum(analytics["risk"].values()),3)
        self.assertEqual(analytics["categories"],{"url":1,"email":1,"message":1})
    def test_html(self):self.assertIn(b"PhishGuard AI",self.request("/")[1])
    def test_health(self):self.assertEqual(self.request("/health")[0],200)
    def test_origin_rejected(self):self.assertEqual(self.request("/scan",{"type":"url","content":"x"},{"Content-Type":"application/json","Origin":"https://other.example"})[0],403)
    def test_wrong_content_type(self):self.assertEqual(self.request("/scan",{"type":"url","content":"x"},{"Content-Type":"text/plain"})[0],400)
    def test_host_rejected(self):self.assertEqual(self.request("/health",headers={"Host":"other.example"})[0],400)
    def test_no_path_traversal(self):self.assertEqual(self.request("/../backend/config.py")[0],404)

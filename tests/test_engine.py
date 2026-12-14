import unittest
from backend.engine import analyze
from backend.models import ScanRequest, ClientError, classify

def scan(category, content, subject=""):
    return analyze(ScanRequest.parse({"type":category,"content":content,"subject":subject}))

class EngineTests(unittest.TestCase):
    def test_normal_url(self): self.assertEqual(scan("url","https://example.org")["risk_score"],0)
    def test_http(self): self.assertEqual(scan("url","http://example.org")["risk_score"],15)
    def test_ip(self): self.assertEqual(scan("url","https://192.0.2.10")["risk_score"],25)
    def test_shortened(self): self.assertEqual(scan("url","https://bit.ly/example")["risk_score"],20)
    def test_long_url(self): self.assertEqual(scan("url","https://example.org/"+"x"*160)["risk_score"],10)
    def test_malformed(self): self.assertIn("malformed", {i["code"] for i in scan("url","not a link")["indicators"]})
    def test_suspicious_url(self): self.assertEqual(scan("url","http://user@192.0.2.1/login")["classification"],"HIGH RISK")
    def test_encoded(self): self.assertIn("encoded",{i["code"] for i in scan("url","https://xn--e1afmkfd.example")["indicators"]})
    def test_subdomains(self): self.assertIn("subdomains",{i["code"] for i in scan("url","https://a.b.c.d.example.org")["indicators"]})
    def test_credential(self): self.assertIn("password",{i["code"] for i in scan("email","Please send your password.")["indicators"]})
    def test_phishing_email(self): self.assertEqual(scan("email","Act now and send your password and OTP. Your account will be suspended.","Urgent")["classification"],"HIGH RISK")
    def test_scam_sms(self): self.assertEqual(scan("message","You won a cash prize. Pay a processing fee and send your OTP.")["classification"],"HIGH RISK")
    def test_benign(self): self.assertEqual(scan("message","Dinner at 7 tonight?")["risk_score"],0)
    def test_empty(self):
        with self.assertRaises(ClientError): scan("url","   ")
    def test_oversized(self):
        with self.assertRaises(ClientError) as c: scan("url","a"*12001)
        self.assertEqual(c.exception.status,413)
    def test_invalid_type(self):
        with self.assertRaises(ClientError): scan("unknown","hello")
    def test_boundaries(self):
        self.assertEqual([classify(x) for x in (0,29,30,59,60,100)],["LOW INDICATORS","LOW INDICATORS","SUSPICIOUS","SUSPICIOUS","HIGH RISK","HIGH RISK"])
    def test_cap(self):
        self.assertEqual(scan("email","Urgent! Account will be suspended. Send your password and OTP. You won a prize. Pay a processing fee. Open the attachment. Gift cards.")["risk_score"],100)
    def test_distinct(self):
        self.assertEqual(scan("message","Urgent urgent urgent! Act now!")["risk_score"],15)
        self.assertEqual(scan("message","http://example.org http://example.org")["risk_score"],15)
    def test_no_link_fetch(self):
        from unittest.mock import patch
        with patch("socket.create_connection",side_effect=AssertionError("network denied")):
            scan("url","https://example.org")

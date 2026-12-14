import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch
from backend.app import dispatch
from backend.repositories.sqlite_repository import SQLiteRepository
from backend.services.scanner_service import ScannerService
from backend.services.notification_service import NotificationService
from backend.lambda_handler import handler

class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.repo=SQLiteRepository(Path(self.tmp.name)/"test.db");self.svc=ScannerService(self.repo,NotificationService("local",True))
    def tearDown(self):self.tmp.cleanup()
    def request(self,method,path,data=None,owner="owner"):
        return dispatch(method,path,json.dumps(data).encode() if data is not None else b"",self.svc,"local",owner)
    def test_health(self):self.assertEqual(self.request("GET","/health")[0],200)
    def test_valid(self):self.assertEqual(self.request("POST","/scan",{"type":"url","content":"https://example.org"})[0],200)
    def test_invalid(self):self.assertEqual(self.request("POST","/scan",{"type":"bad","content":"abc"})[0],400)
    def test_missing(self):self.assertEqual(self.request("POST","/scan",{"type":"url"})[0],400)
    def test_datatype(self):self.assertEqual(self.request("POST","/scan",{"type":[],"content":42})[0],400)
    def test_notify_type(self):self.assertEqual(self.request("POST","/scan",{"type":"url","content":"a","notify":"true"})[0],400)
    def test_unknown(self):self.assertEqual(self.request("POST","/scan",{"type":"url","content":"a","other":"z"})[0],400)
    def test_history(self):self.assertEqual(self.request("GET","/history")[1]["data"],[])
    def test_analytics(self):self.assertEqual(self.request("GET","/analytics")[1]["data"]["total"],0)
    def test_auth(self):self.assertEqual(self.request("GET","/history",owner=None)[0],401)
    def test_missing_route(self):self.assertEqual(self.request("GET","/unknown")[0],404)
    def test_huge(self):self.assertEqual(dispatch("POST","/scan",b"x"*65537,self.svc,"local","owner")[0],413)
    def test_bad_json(self):self.assertEqual(dispatch("POST","/scan",b"{",self.svc,"local","owner")[0],400)
    def test_db_failure(self):
        with patch.object(self.repo,"health",side_effect=RuntimeError()):self.assertEqual(self.request("GET","/health")[0],503)
    def test_internal_failure(self):
        with patch.object(self.repo,"recent",side_effect=RuntimeError("private")):
            status,res=self.request("GET","/history");self.assertEqual(status,500);self.assertNotIn("private",str(res))
    def test_lambda_no_auth(self):self.assertEqual(handler({"requestContext":{}},None)["statusCode"],401)
    def test_lambda_id_token_rejected(self):
        self.assertEqual(handler({"requestContext":{"authorizer":{"jwt":{"claims":{"sub":"a","token_use":"id"}}}}},None)["statusCode"],401)
    def test_lambda_access_token(self):
        event={"requestContext":{"authorizer":{"jwt":{"claims":{"sub":"a","token_use":"access"}}},"http":{"method":"GET"}},"rawPath":"/history"}
        with patch("backend.lambda_handler.get_service",return_value=self.svc):
            self.assertEqual(handler(event,None)["statusCode"],200)

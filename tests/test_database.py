import tempfile
import unittest
import time
from pathlib import Path
from backend.repositories.sqlite_repository import SQLiteRepository
from backend.repositories.dynamodb_repository import DynamoDBRepository
from unittest.mock import Mock

def record(id="x", expiry=None):
    return {"scan_id":id,"category":"url","risk_score":15,"classification":"LOW INDICATORS","timestamp":"2026-12-14T00:00:00+00:00","expires_at":expiry if expiry is not None else int(time.time())+100}

class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/"test.db";self.repo=SQLiteRepository(self.path)
    def tearDown(self): self.temp.cleanup()
    def test_init(self): self.repo.health();self.assertTrue(self.path.exists())
    def test_insert(self):
        r=record();self.repo.save("owner",r);self.assertEqual(self.repo.recent("owner",5),[r])
    def test_persistence(self):
        self.repo.save("owner",record());self.assertEqual(SQLiteRepository(self.path).recent("owner",5)[0]["scan_id"],"x")
    def test_expired(self):
        self.repo.save("owner",record(expiry=0));self.assertEqual(self.repo.recent("owner",5),[])
    def test_owner_isolation(self):
        self.repo.save("a",record());self.assertEqual(self.repo.recent("b",10),[])
    def test_limit(self):
        for i in range(5):self.repo.save("a",record(str(i)))
        self.assertEqual(len(self.repo.recent("a",2)),2)
    def test_metadata_only(self):
        with self.repo.connection() as db:
            columns={r[1] for r in db.execute("PRAGMA table_info(scans)")}
        self.assertEqual(columns,{"owner","scan_id","category","risk_score","classification","timestamp","expires_at"})
    def test_parameterized(self):
        self.repo.save("a",record());self.assertEqual(self.repo.recent("' OR 1=1 --",5),[])
    def test_dynamo_mock(self):
        tbl=Mock();repo=DynamoDBRepository(tbl);r=record()
        repo.save("a",r);self.assertEqual(tbl.put_item.call_args.kwargs["Item"]["owner"],"a")
        tbl.query.return_value={"Items":[{"owner":"a","sort_key":"x",**r},record("old",0)]}
        self.assertEqual(repo.recent("a",5),[r])
        self.assertEqual(tbl.query.call_args.kwargs["ExpressionAttributeValues"],{":owner":"a"})

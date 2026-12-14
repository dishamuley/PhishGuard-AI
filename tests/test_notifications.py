import unittest
from unittest.mock import Mock
from backend.services.notification_service import NotificationService

HIGH={"category":"email","risk_score":75,"classification":"HIGH RISK","scan_id":"test"}
LOW={**HIGH,"classification":"LOW INDICATORS","risk_score":1}

class NotificationTests(unittest.TestCase):
    def test_simulation(self): self.assertEqual(NotificationService("local",True).notify(True,HIGH)["status"],"simulated")
    def test_disabled(self): self.assertEqual(NotificationService("local",False).notify(True,HIGH)["status"],"not_sent")
    def test_opt_in(self): self.assertEqual(NotificationService("local",True).notify(False,HIGH)["status"],"not_sent")
    def test_low_risk(self): self.assertEqual(NotificationService("local",True).notify(True,LOW)["status"],"not_sent")
    def test_topic_missing(self): self.assertEqual(NotificationService("aws",True).notify(True,HIGH)["status"],"not_configured")
    def test_publish(self):
        pub=Mock();res=NotificationService("aws",True,pub,"arn:test").notify(True,HIGH)
        self.assertEqual(res["status"],"published");self.assertEqual(pub.publish.call_args.kwargs["TopicArn"],"arn:test")
    def test_failure(self):
        pub=Mock();pub.publish.side_effect=RuntimeError("secret")
        self.assertEqual(NotificationService("aws",True,pub,"arn:test").notify(True,HIGH)["status"],"failed")

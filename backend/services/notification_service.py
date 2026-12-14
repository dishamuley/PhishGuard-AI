import logging

class NotificationService:
    def __init__(self, mode, enabled, publisher=None, topic=None):
        self.mode, self.enabled, self.publisher, self.topic = mode, enabled, publisher, topic

    def notify(self, opted_in, record):
        if not self.enabled or not opted_in or record["classification"] != "HIGH RISK":
            return {"status": "not_sent", "message": "Notifications are disabled, not requested, or not applicable."}
        if self.mode == "local":
            return {"status": "simulated", "message": "Local notification simulated; no actual email was sent."}
        if not self.publisher or not self.topic:
            return {"status": "not_configured", "message": "Notification topic is not configured."}
        try:
            self.publisher.publish(TopicArn=self.topic, Subject="PhishGuard AI: high-risk scan",
                Message=f"High-risk {record['category']} scan. Score: {record['risk_score']}/100. Scan ID: {record['scan_id']}. No original content included.")
            return {"status": "published", "message": "Alert published to configured SNS topic; delivery is not guaranteed."}
        except Exception:
            logging.warning("SNS notification failed.")
            return {"status": "failed", "message": "Scan saved, but notification could not be published."}

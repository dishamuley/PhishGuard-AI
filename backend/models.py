from dataclasses import dataclass
from datetime import datetime, timezone

class ClientError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status

@dataclass(frozen=True)
class ScanRequest:
    category: str
    content: str
    subject: str
    notify: bool

    @classmethod
    def parse(cls, data):
        from .config import MAX_INPUT, MAX_SUBJECT
        if not isinstance(data, dict):
            raise ClientError("Expected a JSON object.")
        if set(data) - {"type", "content", "subject", "notify"}:
            raise ClientError("Unknown request fields.")
        category = data.get("type")
        if not isinstance(category, str) or category not in {"url", "email", "message"}:
            raise ClientError("Scan type must be url, email or message.")
        content = data.get("content")
        subject = data.get("subject", "")
        notify = data.get("notify", False)
        if not isinstance(content, str) or not content.strip():
            raise ClientError("Enter content to analyze.")
        if not isinstance(subject, str) or (category != "email" and subject.strip()):
            raise ClientError("Subject is available only for email scans.")
        if type(notify) is not bool:
            raise ClientError("Notification preference must be true or false.")
        if len(content) > MAX_INPUT or len(subject) > MAX_SUBJECT:
            raise ClientError("Input exceeds the permitted length.", 413)
        if "\x00" in content or "\x00" in subject:
            raise ClientError("Input contains an invalid character.")
        return cls(category, content.strip(), subject.strip(), notify)

def utc_now():
    return datetime.now(timezone.utc)

def classify(score):
    return "HIGH RISK" if score >= 60 else "SUSPICIOUS" if score >= 30 else "LOW INDICATORS"

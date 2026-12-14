from datetime import timedelta
from collections import Counter
from uuid import uuid4
from ..engine import analyze
from ..models import ScanRequest, utc_now
from ..config import RETENTION_DAYS, MAX_HISTORY, ANALYTICS_LIMIT

class ScannerService:
    def __init__(self, repository, notifier):
        self.repository, self.notifier = repository, notifier

    def scan(self, owner, data):
        request = ScanRequest.parse(data)
        result = analyze(request)
        now = utc_now()
        metadata = {"scan_id": str(uuid4()), "category": request.category,
                    "risk_score": result["risk_score"], "classification": result["classification"],
                    "timestamp": now.isoformat(), "expires_at": int((now + timedelta(days=RETENTION_DAYS)).timestamp())}
        self.repository.save(owner, metadata)
        return {**metadata, **result, "notification": self.notifier.notify(request.notify, metadata)}

    def history(self, owner):
        return self.repository.recent(owner, MAX_HISTORY)

    def analytics(self, owner):
        rows = self.repository.recent(owner, ANALYTICS_LIMIT)
        risk = Counter(r["classification"] for r in rows)
        categories = Counter(r["category"] for r in rows)
        days = Counter(r["timestamp"][:10] for r in rows)
        now = utc_now().date()
        trend = [{"date": (now - timedelta(days=n)).isoformat(), "count": days[(now-timedelta(days=n)).isoformat()]} for n in range(6,-1,-1)]
        return {"total": len(rows), "risk": {k:risk[k] for k in ("HIGH RISK","SUSPICIOUS","LOW INDICATORS")},
                "categories": {k:categories[k] for k in ("url","email","message")},
                "average_score": round(sum(r["risk_score"] for r in rows)/len(rows), 1) if rows else 0,
                "trend": trend, "limit": ANALYTICS_LIMIT, "retention_days": RETENTION_DAYS}

import base64
import json
import os
import logging
from .app import dispatch
from .config import notifications_enabled, MAX_BODY
from .repositories.dynamodb_repository import DynamoDBRepository
from .services.notification_service import NotificationService
from .services.scanner_service import ScannerService

_service = None

def get_service():
    global _service
    if _service is None:
        import boto3
        table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
        topic = os.environ.get("SNS_TOPIC_ARN")
        enabled = notifications_enabled()
        _service = ScannerService(DynamoDBRepository(table), NotificationService("aws", enabled, boto3.client("sns") if enabled and topic else None, topic))
    return _service

def handler(event, context):
    try:
        ctx = event.get("requestContext", {})
        claims = ctx.get("authorizer", {}).get("jwt", {}).get("claims", {})
        owner = claims.get("sub") if claims.get("token_use") == "access" else None
        if not owner:
            status, data = 401, {"ok": False, "error": "Authentication required."}
        else:
            method = ctx.get("http", {}).get("method", "")
            raw = event.get("body") or ""
            if not isinstance(raw, str) or len(raw) > MAX_BODY * 2:
                status, data = 413, {"ok": False, "error": "Request is too large."}
            else:
                headers = {k.lower():v for k,v in (event.get("headers") or {}).items()}
                if method == "POST" and headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                    status, data = 400, {"ok": False, "error": "Expected application/json."}
                else:
                    try:
                        body = base64.b64decode(raw, validate=True) if event.get("isBase64Encoded") else raw.encode()
                        status, data = dispatch(method, event.get("rawPath", ""), body, get_service(), "aws", owner)
                    except (ValueError, UnicodeError):
                        status, data = 400, {"ok": False, "error": "Invalid request encoding."}
    except Exception:
        logging.error("Lambda request failed.")
        status, data = 503, {"ok": False, "error": "Service unavailable."}
    return {"statusCode":status, "headers":{"Content-Type":"application/json", "Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}, "body":json.dumps(data)}

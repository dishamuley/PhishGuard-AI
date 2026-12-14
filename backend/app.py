import json
import logging
from .models import ClientError
from .config import MAX_BODY

def response(status, data):
    return status, data

def dispatch(method, path, body, service, mode, owner):
    """Common router for the local and Lambda transports."""
    try:
        if not owner:
            raise ClientError("Authentication required.", 401)
        if method == "GET" and path == "/health":
            try:
                service.repository.health()
            except Exception:
                logging.error("Storage health check failed.")
                return response(503, {"ok": False, "error": "Storage unavailable."})
            return response(200, {"ok": True, "data": {"status": "healthy", "mode": mode, "notifications_enabled": service.notifier.enabled}})
        if method == "GET" and path == "/history":
            result = service.history(owner)
        elif method == "GET" and path == "/analytics":
            result = service.analytics(owner)
        elif method == "POST" and path == "/scan":
            if len(body) > MAX_BODY:
                raise ClientError("Request is too large.", 413)
            try:
                result = service.scan(owner, json.loads(body))
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise ClientError("Invalid JSON body.")
        else:
            raise ClientError("Endpoint not found.", 404)
        return response(200, {"ok": True, "data": result})
    except ClientError as exc:
        return response(exc.status, {"ok": False, "error": str(exc)})
    except Exception:
        # Deliberately avoid exception details that could include input.
        logging.error("Request failed: %s %s", method if method in ("GET","POST") else "OTHER", "scan" if path == "/scan" else "other")
        return response(500, {"ok": False, "error": "Internal server error."})

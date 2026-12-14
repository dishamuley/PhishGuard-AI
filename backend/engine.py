"""Deterministic, offline string analysis. No network access or execution."""
import ipaddress
import re
from urllib.parse import urlsplit
from .models import classify

# Each distinct indicator contributes its weight once per scan.
URL_RULES = {
    "http": (15, "Unencrypted HTTP", "The link uses HTTP rather than HTTPS."),
    "ip_host": (25, "Numeric network address", "The hostname is an IP address instead of a recognizable domain."),
    "long_url": (10, "Unusually long URL", "Long links can hide destination details."),
    "account_terms": (15, "Account-related terms", "The link contains account, login or verification wording."),
    "shortener": (20, "Shortened link", "A shortening service can conceal the final destination."),
    "userinfo": (25, "Misleading user information", "The URL includes user information before the actual hostname."),
    "subdomains": (10, "Many hostname labels", "The hostname contains unusually many subdomain labels."),
    "encoded": (20, "Encoded or internationalized hostname", "Encoding or non-ASCII characters may make the hostname hard to recognize."),
    "malformed": (30, "Malformed or unsupported URL", "The input is not a clear, valid HTTP(S) URL."),
}
TEXT_RULES = {
    "urgency": (15, "Urgency or pressure", "The content pressures you to act quickly.", r"\b(?:urgent(?:ly)?|immediately|act now|within (?:\d+|one|two) (?:minutes?|hours?)|final warning|limited time|don't delay)\b"),
    "suspension": (20, "Account suspension threat", "The content threatens to block, suspend or close an account.", r"\b(?:account|access|service)\b[^\n.!?]{0,55}\b(?:suspend(?:ed)?|block(?:ed)?|clos(?:e|ed)|terminat(?:e|ed))\b|\b(?:suspend|block|close)\b[^\n.!?]{0,35}\b(?:account|access)\b"),
    "password": (25, "Password or credential request", "The content appears to solicit passwords or login credentials.", r"\b(?:enter|send|provide|share|confirm|verify|submit|update|reply with)\b[^\n.!?]{0,45}\b(?:passwords?|credentials|login details|credit card details|card number|bank details)\b"),
    "otp": (30, "OTP or PIN request", "The content appears to request a one-time code or PIN.", r"\b(?:enter|send|provide|share|confirm|verify|submit|reply with)\b[^\n.!?]{0,45}\b(?:otp|pin|one[- ]time (?:password|code)|verification code|security code)\b"),
    "prize": (25, "Unexpected prize or reward", "The content includes prize, lottery or reward-claim wording.", r"\b(?:won|winner|lottery|claim (?:your|the) (?:prize|reward|gift)|free reward|cash prize|jackpot)\b"),
    "payment": (20, "Suspicious payment request", "The content requests payment, transfer or an advance fee.", r"\b(?:pay (?:now|a fee|the fee|today|the amount)|transfer (?:money|funds)|advance fee|processing fee|registration fee|send money|payment required|pay to claim)\b"),
    "giftcard": (30, "Gift card payment", "The content mentions gift cards as a potential payment method.", r"\b(?:gift cards?|voucher codes?|prepaid cards?)\b"),
    "attachment": (15, "Attachment prompt", "The content encourages opening or enabling an attachment.", r"\b(?:open|download|enable macros|view)\b[^\n.!?]{0,40}\b(?:attachment|attached file|invoice|document|macros)\b"),
}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "ow.ly", "buff.ly", "cutt.ly", "rb.gy"}
LINK = re.compile(r"(?i)https?://[^\s<>\x22\x27]+|\bwww\.[^\s<>\x22\x27]+")

def url_flags(value):
    found = set()
    if len(value) > 150:
        found.add("long_url")
    if any(c.isspace() or ord(c) < 32 for c in value):
        found.add("malformed")
    try:
        candidate = value if "://" in value else "https://" + value
        parsed = urlsplit(candidate)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            return found | {"malformed"}
        host = parsed.hostname.rstrip(".").lower()
        # Accessing port validates its string/range; IPv6 handled by urlsplit.
        _ = parsed.port
        if parsed.scheme.lower() == "http":
            found.add("http")
        if parsed.username is not None or parsed.password is not None:
            found.add("userinfo")
        try:
            ipaddress.ip_address(host)
            found.add("ip_host")
        except ValueError:
            if re.fullmatch(r"(?:0x[0-9a-f]+|\d+)(?:\.(?:0x[0-9a-f]+|\d+))*", host):
                found.add("ip_host")
            else:
                ascii_host = host.encode("idna").decode("ascii")
                labels = ascii_host.split(".")
                if not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x, re.I) for x in labels) or len(labels) < 2:
                    found.add("malformed")
                if len(labels) >= 5:
                    found.add("subdomains")
        if host in SHORTENERS or any(host.endswith("." + s) for s in SHORTENERS):
            found.add("shortener")
        if "%" in host or any(ord(c) > 127 for c in host) or any(x.startswith("xn--") for x in host.split(".")):
            found.add("encoded")
        if re.search(r"(?i)(?:login|sign[-_]?in|verify|verification|password|account|secure[-_]?update|credential|wallet|update[-_]?payment)", candidate):
            found.add("account_terms")
    except (ValueError, UnicodeError):
        found.add("malformed")
    return found

def analyze(request):
    flags = set()
    if request.category == "url":
        flags.update(url_flags(request.content))
    else:
        combined = request.subject + "\n" + request.content
        for key, (_, _, _, pattern) in TEXT_RULES.items():
            if re.search(pattern, combined, re.IGNORECASE):
                flags.add(key)
        for link in LINK.findall(combined):
            flags.update(url_flags(link.rstrip(".,;!?) ]")))
    rules = {**URL_RULES, **TEXT_RULES}
    indicators = [{"code": key, "weight": rules[key][0], "name": rules[key][1], "explanation": rules[key][2]}
                  for key in sorted(flags)]
    score = min(100, sum(item["weight"] for item in indicators))
    classification = classify(score)
    advice = {
        "HIGH RISK": ["Do not click links, open attachments, reply, or send money or codes.", "Verify the request through a trusted contact or official website you navigate to independently.", "Report the content to the relevant organization or security team."],
        "SUSPICIOUS": ["Pause before interacting and verify the sender independently.", "Do not disclose passwords, OTPs, or payment information.", "Use an official site or app instead of links in the content."],
        "LOW INDICATORS": ["No strong rule-based indicators were found. This does not prove the content is safe.", "Verify unexpected requests and inspect links independently before interacting."],
    }[classification]
    return {"risk_score": score, "classification": classification, "indicators": indicators,
            "explanation": "Score is the sum of distinct rule weights, capped at 100. It is not a probability or a measured prediction.",
            "recommendations": advice}

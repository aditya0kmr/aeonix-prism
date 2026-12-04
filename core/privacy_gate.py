"""
PRIVACY GATE (AZ-050) Pre-Egress Scrubber & Hard-Coded FINANCE-LOCK.
Reuses sanitize_sensitive_data from core.aadya_learning and enforces strict PII/secret redaction
plus hard quarantine for PRIVATE / BIOMETRIC / FORENSIC_LOCAL / SHADOW-CHAMBER scopes.
"""

import re
from typing import Any, Dict, List, Tuple

try:
    from core.aadya_learning import sanitize_sensitive_data
except ImportError:
    from aeonix.core.aadya_learning import sanitize_sensitive_data

QUARANTINED_SCOPES = {"PRIVATE", "BIOMETRIC", "FORENSIC_LOCAL", "SHADOW-CHAMBER", "SHADOW_CHAMBER"}

_REDACTION_RULES: List[Tuple[str, re.Pattern, str]] = [
    ("bearer_or_api_key", re.compile(r"(?i)(Bearer\s+[A-Za-z0-9._\-]{8,}|(?:sk|gsk|csk|or|AIza)[A-Za-z0-9_\-]{10,})"), "[REDACTED_KEY]"),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    ("aadhaar_like", re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[REDACTED_ID]"),
    ("pan_like", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[REDACTED_PAN]"),
    ("phone", re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"), "[REDACTED_PHONE]"),
    ("private_ip", re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})\b"), "[REDACTED_IP]"),
]

_FINANCE_LOCK_PATTERN = re.compile(
    r"(?i)(upi://|@[a-z0-9._-]*upi\b|\b(?:upi|vpa|neft|rtgs|imps|razorpay|paytm|phonepe|gpay|stripe|paypal|credit\s*card|debit\s*card|cvv|bank\s*transfer|wire\s*transfer|send\s*money|pay\s+\d+|rupees|inr|rs\.?\s*\d+)\b)"
)


def check_finance_lock(text: str) -> Tuple[bool, str]:
    """Returns (is_blocked, reason) if text touches banking, UPI, cards, or monetary transfers."""
    if not text:
        return False, ""
    m = _FINANCE_LOCK_PATTERN.search(text)
    if m:
        return True, f"FINANCE_LOCK_TRIGGERED: '{m.group(0)}' is permanently blocked on POCO & Lavender"
    return False, ""


def is_cloud_allowed(privacy_scope: str = "PUBLIC_SAFE") -> bool:
    norm = (privacy_scope or "PUBLIC_SAFE").strip().upper()
    return norm not in QUARANTINED_SCOPES and norm == "PUBLIC_SAFE"


def scrub_for_egress(text: str, privacy_scope: str = "PUBLIC_SAFE") -> Dict[str, Any]:
    """
    Scrubs PII/secrets deterministically before any outbound cloud call.
    Returns {allowed_cloud, redacted_text, redacted_fields, privacy_scope}.
    """
    norm_scope = (privacy_scope or "PUBLIC_SAFE").strip().upper()
    cleaned = str(sanitize_sensitive_data(text or ""))
    redacted_fields: List[str] = []
    for label, pattern, replacement in _REDACTION_RULES:
        if pattern.search(cleaned):
            cleaned = pattern.sub(replacement, cleaned)
            redacted_fields.append(label)

    return {
        "privacy_scope": norm_scope,
        "allowed_cloud": is_cloud_allowed(norm_scope),
        "redacted_text": cleaned,
        "redacted": bool(redacted_fields) or cleaned != (text or ""),
        "redacted_fields": redacted_fields,
    }

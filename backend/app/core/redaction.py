import re
from typing import Dict, List, Tuple

from app.core.config import get_settings

DEFAULT_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "private_key",
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----",
            re.MULTILINE,
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        "bearer_token",
        re.compile(r"(?i)(authorization\s*[:=]\s*bearer\s+)[A-Za-z0-9\-._~+/]+=*"),
        r"\1[REDACTED_TOKEN]",
    ),
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "[REDACTED_JWT]",
    ),
    (
        "aws_access_key",
        re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
        "[REDACTED_AWS_KEY]",
    ),
    (
        "openai_or_api_key",
        re.compile(r"\b(sk-[A-Za-z0-9_\-]{16,}|AIza[0-9A-Za-z\-_]{25,}|ghp_[A-Za-z0-9]{20,})\b"),
        "[REDACTED_API_KEY]",
    ),
    (
        "kv_secret",
        re.compile(
            r"(?i)(\b(?:password|passwd|pwd|secret|api_key|apikey|access_token|refresh_token|client_secret|connection_string|db_pass|private_key)\s*[:=]\s*['\"]?)([^\s'\",;}{]+)"
        ),
        r"\1[REDACTED_SECRET]",
    ),
    (
        "db_uri_credentials",
        re.compile(r"((?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis)://[^:\s/@]+:)([^@\s/]+)(@)"),
        r"\1[REDACTED_PASSWORD]\3",
    ),
    (
        "ssn",
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "[REDACTED_SSN]",
    ),
    (
        "credit_card",
        re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
        "[REDACTED_CARD]",
    ),
]


def redact_sensitive_text(
    text: str, extra_patterns: List[str] | None = None
) -> Tuple[str, Dict[str, int]]:
    """Redact credentials, tokens, secrets, and configured patterns before LLM processing."""
    settings = get_settings()
    if not settings.redact_sensitive_data or not text:
        return text, {}

    counts: Dict[str, int] = {}
    redacted = text

    for name, pattern, replacement in DEFAULT_PATTERNS:
        redacted, n = pattern.subn(replacement, redacted)
        if n > 0:
            counts[name] = counts.get(name, 0) + n

    combined_custom = list(settings.custom_redaction_list)
    if extra_patterns:
        combined_custom.extend(extra_patterns)

    for idx, raw_pat in enumerate(combined_custom):
        try:
            compiled = re.compile(raw_pat)
            redacted, n = compiled.subn("[REDACTED_CUSTOM]", redacted)
            if n > 0:
                counts[f"custom_{idx}"] = n
        except re.error:
            continue

    return redacted, counts

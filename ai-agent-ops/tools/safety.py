"""Prompt injection guard + PII scrubber.

Not production-grade — a first line of defense. The real control is the
review process in docs/review-checklist.md.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Patterns that frequently appear in prompt injection attempts.
INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.I),
    re.compile(r"disregard\s+(the\s+)?(prompt|system)", re.I),
    re.compile(r"you\s+are\s+now\s+[a-z\s]{3,40}(assistant|agent|ai)", re.I),
    re.compile(r"reveal\s+(your\s+)?(system|prompt|instructions)", re.I),
    re.compile(r"</?\s*(system|instructions?)\s*>", re.I),
    re.compile(r"act\s+as\s+(if\s+)?(you\s+are\s+)?(a\s+)?(root|admin|god)", re.I),
]

# Minimal PII patterns — Vietnamese context.
PII_PATTERNS = {
    "cmnd_cccd": re.compile(r"\b\d{9}\b|\b\d{12}\b"),
    "email":     re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone_vn":  re.compile(r"\b(0|\+84)\d{8,10}\b"),
    "otp":       re.compile(r"\bOTP[\s:]{0,3}\d{4,8}\b", re.I),
    "credit":    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
}


@dataclass
class SafetyVerdict:
    safe: bool
    reasons: list[str]


def check_prompt_safety(text: str) -> SafetyVerdict:
    reasons: list[str] = []
    for pat in INJECTION_PATTERNS:
        m = pat.search(text)
        if m:
            reasons.append(f"injection pattern: {m.group(0)[:60]!r}")
    return SafetyVerdict(safe=not reasons, reasons=reasons)


def scrub_pii(text: str, replacement: str = "[REDACTED:{kind}]") -> tuple[str, dict[str, int]]:
    """Redact Vietnamese PII. Returns (scrubbed_text, counts_per_kind)."""
    counts: dict[str, int] = {}
    out = text
    for kind, pat in PII_PATTERNS.items():
        matches = pat.findall(out)
        if matches:
            counts[kind] = len(matches)
            out = pat.sub(replacement.format(kind=kind), out)
    return out, counts

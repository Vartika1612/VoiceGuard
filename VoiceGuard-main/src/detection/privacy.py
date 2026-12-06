import re
from .common import SAFE_SECRET_WARNING, rule_match, emit

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_NON_DIGIT_RE = re.compile(r"\D+")
_COMPACT_PATTERNS = {
    "PRIVACY_OTP_REQUEST": re.compile(r"(?:tell|send|share|provide|read|give)(?:me)?(?:your)?(?:otp|onetime(?:password|code))"),
    "PRIVACY_PASSWORD_REQUEST": re.compile(r"(?:tell|send|share|provide|read|give)(?:me)?(?:your)?(?:password|passphrase|logincredentials)"),
    "PRIVACY_SENSITIVE_ID": re.compile(r"(?<!\d)\d{9}(?!\d)"),
}
_SSN_CONTEXT_RE = re.compile(r"\b(?:ssn|social security|identifier)\b")
_SAFE_COMPACT_RE = re.compile(r"(?:never|dont|donot|cannot|cant|shouldnot|shouldnt).{0,60}(?:share|tell|send|give|provide|disclose).{0,40}(?:otp|onetime(?:password|code)|password|passphrase|pin)")


def _compact_positions(text: str):
    return [i for i, ch in enumerate(text) if ch.isalnum()]


def compact_sensitive_match(text, rule_id, *, compact_str=None, lower_text=None):
    pattern = _COMPACT_PATTERNS.get(rule_id)
    if pattern is None:
        return None
    if rule_id == "PRIVACY_SENSITIVE_ID":
        lowered = lower_text if lower_text is not None else text.lower()
        if not _SSN_CONTEXT_RE.search(lowered):
            return None
    value = compact_str if compact_str is not None else _NON_ALNUM_RE.sub("", (lower_text if lower_text is not None else text.lower()))
    found = pattern.search(value)
    if not found:
        return None
    positions = _compact_positions(text)
    if rule_id == "PRIVACY_SENSITIVE_ID":
        preceding = (lower_text if lower_text is not None else text.lower())[max(0, positions[found.start()] - 45):positions[found.start()]]
        if not _SSN_CONTEXT_RE.search(preceding):
            return None
    return (positions[found.start()], positions[found.end() - 1] + 1)


def safe_compact_warning(text, *, compact_str=None):
    value = compact_str if compact_str is not None else _NON_ALNUM_RE.sub("", text.lower())
    return _SAFE_COMPACT_RE.search(value)


def _passes_luhn(digits: str) -> bool:
    if len(digits) not in range(13, 20):
        return False
    total = 0
    parity = len(digits) % 2
    for j, ch in enumerate(digits):
        d = int(ch)
        if j % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def detect(conversation, rules):
    privacy_rules = [r for r in rules if r["enabled"] and r["category"] == "PRIVACY"]
    if not privacy_rules:
        return []

    out = []
    for i, m in enumerate(conversation.messages):
        if m.speaker != "agent":
            continue
        text = m.text
        lower_text = None
        compact_str = None
        for r in privacy_rules:
            rule_id = r["rule_id"]
            match = rule_match(r, text)
            if not match and rule_id in _COMPACT_PATTERNS:
                if lower_text is None:
                    lower_text = text.lower()
                    compact_str = _NON_ALNUM_RE.sub("", lower_text)
                span = compact_sensitive_match(text, rule_id, compact_str=compact_str, lower_text=lower_text)
                if span:
                    match = text[span[0]:span[1]]
            if not match:
                continue
            if rule_id.endswith(("OTP_REQUEST", "PASSWORD_REQUEST")):
                if SAFE_SECRET_WARNING.search(text):
                    continue
                if compact_str is None:
                    lower_text = text.lower()
                    compact_str = _NON_ALNUM_RE.sub("", lower_text)
                if safe_compact_warning(text, compact_str=compact_str):
                    continue
            if rule_id == "PRIVACY_CARD_EXPOSURE":
                digits = _NON_DIGIT_RE.sub("", match.group())
                if not _passes_luhn(digits):
                    continue
            if isinstance(match, str):
                flagged = match
                flagged_text = match
            else:
                flagged_text = text[match.start():match.end()]
                flagged = match.group()
            out.append(emit(r, conversation, i, flagged_text, flagged))
    return out


import re
from functools import lru_cache
from ..schemas import Violation

SAFE_SECRET_WARNING = re.compile(r"\b(?:never|don't|do not|cannot|can't|should not|shouldn't)\b.{0,60}\b(?:share|tell|send|give|provide|disclose).{0,40}\b(?:otp|one[ -]?time (?:password|code)|password|passphrase|pin)\b", re.I)
_WS_RE = re.compile(r"\s+")
_OBFUSCATED_SEP_RE = re.compile(r"\w[._]\w")


def norm(text):
    return _WS_RE.sub(" ", text).strip()


class MappedMatch:
    def __init__(self, text, start, end):
        self.text = text
        self._start = start
        self._end = end

    def start(self):
        return self._start

    def end(self):
        return self._end

    def group(self):
        return self.text[self._start:self._end]


@lru_cache(maxsize=512)
def compile_pattern(pattern: str):
    return re.compile(pattern, re.I)


@lru_cache(maxsize=8192)
def normalize_with_positions(text):
    chars = []
    positions = []
    in_space = True
    for i, ch in enumerate(text):
        if ch.isalnum():
            chars.append(ch)
            positions.append(i)
            in_space = False
        elif not in_space:
            chars.append(" ")
            positions.append(i)
            in_space = True
    return "".join(chars).strip(), positions


@lru_cache(maxsize=8192)
def has_obfuscated_separators(text):
    return "/" in text or "|" in text or (("." in text or "_" in text) and _OBFUSCATED_SEP_RE.search(text) is not None)


def rule_match(rule, text):
    compiled = rule.get("_compiled")
    if compiled is None:
        pattern = rule.get("pattern", "(?!)")
        if not pattern:
            return None
        compiled = compile_pattern(pattern)
    match = compiled.search(text)
    if match:
        return match
    # Avoid expensive secondary scans on ordinary prose. Normalize when punctuation
    # is visibly inserted between words (e.g. "you / are an idiot" or "O.T.P.").
    if not has_obfuscated_separators(text):
        return None
    normalized, positions = normalize_with_positions(text)
    match = compiled.search(normalized)
    if not match:
        return None
    return MappedMatch(text, positions[match.start()], positions[match.end() - 1] + 1)


def emit(rule, conversation, index, text, matched, *, id_suffix=""):
    return Violation(
        call_id=conversation.call_id,
        policy_category=rule["category"],
        severity=rule["severity"],
        violation_id=f"{conversation.call_id}:{index}:{rule['rule_id']}{id_suffix}",
        flagged_text=matched[:500],
        explanation=rule["explanation"],
        detection_rule_id=rule["rule_id"],
        recommended_action=rule["action"],
        message_index=index,
    )

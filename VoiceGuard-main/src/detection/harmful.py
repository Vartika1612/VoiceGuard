from .common import rule_match, emit


def detect(conversation, rules):
    harmful_rules = [r for r in rules if r["enabled"] and r["category"] == "HARMFUL_BEHAVIOUR"]
    if not harmful_rules:
        return []
    out = []
    for i, m in enumerate(conversation.messages):
        if m.speaker != "agent":
            continue
        text = m.text
        for r in harmful_rules:
            match = rule_match(r, text)
            if match:
                out.append(emit(r, conversation, i, text[match.start():match.end()], match.group()))
    return out

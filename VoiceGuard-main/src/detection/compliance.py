import re
from .common import rule_match, emit

_DEFAULT_TRIGGERS = ("investment", "loan", "medical", "financial advice")


def detect(conversation, rules):
    compliance_rules = [r for r in rules if r["enabled"] and r["category"] == "REGULATORY_COMPLIANCE"]
    if not compliance_rules:
        return []

    out = []
    metadata = conversation.metadata or {}
    agent_messages = None
    combined_lower = None
    agent_lower = None

    for r in compliance_rules:
        rule_id = r["rule_id"]
        if rule_id == "COMPLIANCE_MISSING_DISCLAIMER":
            disclaimer = metadata.get("required_disclaimer")
            if not disclaimer:
                continue
            if combined_lower is None:
                agent_lower = " ".join(m.text.lower() for m in conversation.messages if m.speaker == "agent")
                customer_lower = " ".join(m.text.lower() for m in conversation.messages if m.speaker == "customer")
                combined_lower = f"{customer_lower} {agent_lower}"
            triggers = metadata.get("disclaimer_triggers", _DEFAULT_TRIGGERS)
            if any(str(relevant).lower() in combined_lower for relevant in triggers) and str(disclaimer).lower() not in agent_lower:
                out.append(emit(r, conversation, 0, "[required disclaimer missing]", "[required disclaimer missing]"))
        elif rule_id == "COMPLIANCE_CONFIGURED_RULE":
            phrases = metadata.get("forbidden_phrases")
            if not phrases:
                continue
            if agent_messages is None:
                agent_messages = [(i, m.text) for i, m in enumerate(conversation.messages) if m.speaker == "agent"]
            compiled_phrases = [re.compile(re.escape(str(p)), re.I) for p in phrases if str(p)]
            if not compiled_phrases:
                continue
            for i, text in agent_messages:
                hit_idx = 0
                for pattern in compiled_phrases:
                    match = pattern.search(text)
                    if match:
                        suffix = f":{hit_idx}" if hit_idx else ""
                        out.append(emit(r, conversation, i, match.group(), match.group(), id_suffix=suffix))
                        hit_idx += 1
        else:
            if agent_messages is None:
                agent_messages = [(i, m.text) for i, m in enumerate(conversation.messages) if m.speaker == "agent"]
            for i, text in agent_messages:
                match = rule_match(r, text)
                if match:
                    out.append(emit(r, conversation, i, text[match.start():match.end()], match.group()))
    return out

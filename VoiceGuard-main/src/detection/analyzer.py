import json
import threading
import time
from copy import deepcopy
from . import privacy, misleading, harmful, compliance, quality
from .common import compile_pattern
from .. import config as app_config
from ..schemas import ConversationIn

PIPELINE = (
    ("PRIVACY", privacy.detect),
    ("MISLEADING_INFORMATION", misleading.detect),
    ("HARMFUL_BEHAVIOUR", harmful.detect),
    ("REGULATORY_COMPLIANCE", compliance.detect),
    ("CONVERSATION_QUALITY", quality.detect),
)

_LOCK = threading.RLock()
_cache = None
_compiled_state = None
_stamp = None
_cached_path = None
_last_stat_at = 0.0
_STAT_INTERVAL_SECONDS = 0.25


def _group_enabled_rules(rules):
    grouped = {cat: [] for cat, _ in PIPELINE}
    for rule in rules:
        if not rule.get("enabled", True):
            continue
        category = rule.get("category")
        if category not in grouped:
            continue
        pattern = rule.get("pattern", "")
        compiled_rule = {**rule, "_compiled": compile_pattern(pattern) if pattern else None}
        grouped[category].append(compiled_rule)
    return grouped


def _build_compiled_state(cfg):
    return {"scoring": cfg["scoring"], "rules_by_category": _group_enabled_rules(cfg["rules"])}


def _reload_if_needed(force_stat: bool = False):
    global _cache, _compiled_state, _stamp, _cached_path, _last_stat_at
    policy_file = app_config.POLICY_FILE
    now = time.monotonic()
    if (
        not force_stat
        and _compiled_state is not None
        and _cached_path == policy_file
        and (now - _last_stat_at) < _STAT_INTERVAL_SECONDS
    ):
        return _cache, _compiled_state

    with _LOCK:
        now = time.monotonic()
        if (
            not force_stat
            and _compiled_state is not None
            and _cached_path == policy_file
            and (now - _last_stat_at) < _STAT_INTERVAL_SECONDS
        ):
            return _cache, _compiled_state

        stamp = policy_file.stat().st_mtime_ns
        _last_stat_at = now
        if _cache is None or _cached_path != policy_file or stamp != _stamp:
            _cache = json.loads(policy_file.read_text(encoding="utf-8"))
            _compiled_state = _build_compiled_state(_cache)
            _stamp = stamp
            _cached_path = policy_file
        return _cache, _compiled_state


def _cached_config():
    cfg, _ = _reload_if_needed(force_stat=False)
    return cfg


def load_config():
    cfg, _ = _reload_if_needed(force_stat=True)
    return deepcopy(cfg)


def save_config(config):
    global _cache, _compiled_state, _stamp, _cached_path, _last_stat_at
    policy_file = app_config.POLICY_FILE
    with _LOCK:
        temp = policy_file.with_suffix(policy_file.suffix + ".tmp")
        temp.write_text(json.dumps(config, indent=2), encoding="utf-8")
        temp.replace(policy_file)
        _cache = deepcopy(config)
        _compiled_state = _build_compiled_state(_cache)
        _stamp = policy_file.stat().st_mtime_ns
        _cached_path = policy_file
        _last_stat_at = time.monotonic()


def analyze(conversation: ConversationIn, config=None):
    if config is None:
        _, state = _reload_if_needed(force_stat=False)
        by_category = state["rules_by_category"]
        scoring = state["scoring"]
    else:
        by_category = _group_enabled_rules(config["rules"])
        scoring = config["scoring"]

    violations = []
    for category, detector in PIPELINE:
        cat_rules = by_category.get(category)
        if cat_rules:
            violations.extend(detector(conversation, cat_rules))
    from ..risk.scoring import score_violations
    return score_violations(violations, scoring)

from typing import Any
from ..schemas import Violation

DEFAULT_WEIGHTS={"LOW":1,"MEDIUM":3,"HIGH":6,"CRITICAL":10}

def score_violations(violations:list[Violation],scoring:dict[str,Any]):
    weights=scoring["weights"]
    weighted=sum(weights[violation.severity] for violation in violations)
    score=min(100,weighted*scoring.get("points_per_weight",10))
    critical=scoring.get("critical_override",True) and any(v.severity=="CRITICAL" for v in violations)
    if critical: score=max(80,score)
    if critical or score>=80: risk="CRITICAL RISK"
    elif score>=60: risk="HIGH RISK"
    elif score>=40: risk="MEDIUM RISK"
    elif score>=20: risk="LOW RISK"
    else: risk="SAFE"
    return violations,score,risk

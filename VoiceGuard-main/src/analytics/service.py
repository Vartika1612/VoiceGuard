import csv
import io
from datetime import timedelta
from sqlalchemy import select, func, case
from sqlalchemy.orm import Session
from ..config import DATABASE_URL
from ..models import Audit, ViolationRecord

_RISK_LEVELS = ("SAFE", "LOW RISK", "MEDIUM RISK", "HIGH RISK", "CRITICAL RISK")
_EXPORT_COLUMNS = (
    "call_id",
    "violation_id",
    "policy_category",
    "severity",
    "flagged_text",
    "explanation",
    "detection_rule_id",
    "recommended_action",
    "message_index",
)


def overview(db: Session):
    rows = db.execute(
        select(
            Audit.call_id,
            Audit.agent_id,
            Audit.timestamp,
            Audit.risk_score,
            Audit.risk_category,
            Audit.violations,
            Audit.metadata_json,
        )
    ).all()
    total = len(rows)
    categories = {}
    severities = {}
    agents = {}
    daily = {}
    weekly = {}
    high = []
    risk_distribution = {name: 0 for name in _RISK_LEVELS}
    violation_count = 0
    clean = 0
    tp = fp = fn = labeled = 0

    for call, agent, ts, score, risk, violations, metadata in rows:
        risk_distribution[risk] = risk_distribution.get(risk, 0) + 1
        v_len = len(violations)
        if v_len == 0:
            clean += 1
        item = agents.get(agent)
        if item is None:
            item = {"agent_id": agent, "calls": 0, "violations": 0, "critical_calls": 0}
            agents[agent] = item
        item["calls"] += 1
        item["violations"] += v_len
        if risk == "CRITICAL RISK":
            item["critical_calls"] += 1

        day = ts.date().isoformat()
        daily[day] = daily.get(day, 0) + v_len
        week = (ts - timedelta(days=ts.weekday())).date().isoformat()
        weekly[week] = weekly.get(week, 0) + v_len

        if len(high) < 500 and risk in {"HIGH RISK", "CRITICAL RISK"}:
            high.append({"call_id": call, "agent_id": agent, "risk_score": score, "risk_category": risk})

        predicted = set()
        for violation in violations:
            violation_count += 1
            category = violation["policy_category"]
            severity = violation["severity"]
            categories[category] = categories.get(category, 0) + 1
            severities[severity] = severities.get(severity, 0) + 1
            predicted.add(category)

        expected = metadata.get("expected_violations") if metadata else None
        if expected is not None:
            labeled += 1
            truth = set(expected)
            tp += len(predicted & truth)
            fp += len(predicted - truth)
            fn += len(truth - predicted)

    return {
        "total_calls": total,
        "total_violations": violation_count,
        "compliance_percentage": round(clean / total * 100, 2) if total else 100.0,
        "critical_conversations": risk_distribution["CRITICAL RISK"],
        "risk_distribution": risk_distribution,
        "by_category": categories,
        "by_severity": severities,
        "by_agent": list(agents.values()),
        "high_risk_conversations": high,
        "daily_trend": [{"date": key, "violations": value} for key, value in sorted(daily.items())[-30:]],
        "weekly_trend": [{"week": key, "violations": value} for key, value in sorted(weekly.items())[-12:]],
        "evaluation": {
            "labeled_calls": labeled,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        },
    }


def trend_data(db: Session):
    daily = {}
    weekly = {}
    if DATABASE_URL.startswith("sqlite"):
        rows = db.execute(select(Audit.timestamp, func.coalesce(func.json_array_length(Audit.violations), 0))).all()
        for ts, v_len in rows:
            day = ts.date().isoformat()
            daily[day] = daily.get(day, 0) + v_len
            week = (ts - timedelta(days=ts.weekday())).date().isoformat()
            weekly[week] = weekly.get(week, 0) + v_len
    else:
        rows = db.execute(select(Audit.timestamp, Audit.violations)).all()
        for ts, violations in rows:
            v_len = len(violations or ())
            day = ts.date().isoformat()
            daily[day] = daily.get(day, 0) + v_len
            week = (ts - timedelta(days=ts.weekday())).date().isoformat()
            weekly[week] = weekly.get(week, 0) + v_len
    return {
        "daily": [{"date": key, "violations": value} for key, value in sorted(daily.items())[-30:]],
        "weekly": [{"week": key, "violations": value} for key, value in sorted(weekly.items())[-12:]],
    }


def agent_stats(db: Session, limit: int, offset: int):
    query = (
        select(
            Audit.agent_id,
            func.count(Audit.id).label("calls"),
            func.avg(Audit.risk_score).label("average_risk"),
            func.sum(case((Audit.risk_category == "CRITICAL RISK", 1), else_=0)).label("critical_calls"),
        )
        .group_by(Audit.agent_id)
        .order_by(func.count(Audit.id).desc())
        .offset(offset)
        .limit(limit)
    )
    return [
        {
            "agent_id": row.agent_id,
            "calls": row.calls,
            "average_risk": round(float(row.average_risk or 0), 2),
            "critical_calls": int(row.critical_calls or 0),
        }
        for row in db.execute(query).all()
    ]


def violation_report(db: Session):
    rows = db.execute(
        select(
            ViolationRecord.call_id,
            ViolationRecord.violation_id,
            ViolationRecord.policy_category,
            ViolationRecord.severity,
            ViolationRecord.flagged_text,
            ViolationRecord.explanation,
            ViolationRecord.detection_rule_id,
            ViolationRecord.recommended_action,
            ViolationRecord.message_index,
        )
    ).all()
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(_EXPORT_COLUMNS)
    writer.writerows(rows)
    return buf.getvalue()

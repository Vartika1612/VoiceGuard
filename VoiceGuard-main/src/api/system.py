from fastapi import APIRouter, Depends
from sqlalchemy import Text, case, cast, func, or_, select
from sqlalchemy.orm import Session
from ..config import DATABASE_URL
from ..database import get_db
from ..models import Audit

router = APIRouter(tags=["system"])


@router.get("/system/health")
@router.get("/health")
def health(db: Session = Depends(get_db)):
    total, avg, bad_scores = db.execute(
        select(
            func.count(Audit.id),
            func.avg(Audit.processing_ms),
            func.sum(case(((Audit.risk_score < 0) | (Audit.risk_score > 100), 1), else_=0)),
        )
    ).one()
    total = total or 0
    avg = avg or 0
    bad = int(bad_scores or 0)

    if total == 0:
        total_checks = 0
    elif DATABASE_URL.startswith("sqlite"):
        total_checks = int(
            db.scalar(select(func.coalesce(func.sum(func.json_array_length(Audit.invariant_results)), 0))) or 0
        )
        inv_text = cast(Audit.invariant_results, Text)
        suspect_groups = db.scalars(
            select(Audit.invariant_results).where(
                or_(
                    inv_text.ilike("%false%"),
                    inv_text.ilike("%null%"),
                    ~inv_text.contains('"passed"'),
                )
            )
        ).all()
        bad += sum(not check.get("passed", False) for group in suspect_groups for check in (group or []))
    else:
        groups = db.scalars(select(Audit.invariant_results)).all()
        total_checks = sum(len(group or []) for group in groups)
        bad += sum(not check.get("passed", False) for group in groups for check in (group or []))

    return {
        "status": "ok",
        "total_records": total,
        "average_processing_ms": round(avg, 4),
        "invariant_checks": total_checks,
        "invariant_failures": bad,
        "invariants": "PASS" if not bad else "FAIL",
    }


@router.get("/system/invariants")
def invariant_report(limit: int = 100, db: Session = Depends(get_db)):
    rows = db.execute(
        select(Audit.call_id, Audit.invariant_results).order_by(Audit.analyzed_at.desc()).limit(limit)
    ).all()
    results = [{"call_id": call_id, **check} for call_id, checks in rows for check in (checks or [])]
    return {
        "checked_calls": len(rows),
        "checks": len(results),
        "passed": sum(item["passed"] for item in results),
        "failed": sum(not item["passed"] for item in results),
        "results": results,
    }

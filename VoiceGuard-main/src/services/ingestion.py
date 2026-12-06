from datetime import datetime, timezone
import threading
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..models import Audit, EvaluationLabel, ViolationRecord
from ..schemas import ConversationIn, AuditResponse
from ..detection.analyzer import analyze
from ..invariants import verify_conversation


class DuplicateCallError(Exception):
    pass


WRITE_LOCK = threading.RLock()
_ID_CHUNK_SIZE = 500


def _create_audit(conversation: ConversationIn, db: Session, *, commit=True, unique_prevalidated=False):
    if not unique_prevalidated and db.scalar(select(Audit.id).where(Audit.call_id == conversation.call_id)):
        raise DuplicateCallError(conversation.call_id)
    started = datetime.now(timezone.utc)
    violations, score, risk = analyze(conversation)
    invariants = verify_conversation(conversation, violations, score, risk, db, unique_prevalidated=unique_prevalidated)
    analyzed_at = datetime.now(timezone.utc)
    violation_dicts = [v.model_dump() for v in violations]
    row = Audit(
        call_id=conversation.call_id,
        agent_id=conversation.agent_id,
        customer_id=conversation.customer_id,
        timestamp=conversation.timestamp,
        duration_seconds=conversation.duration_seconds,
        messages=[m.model_dump(mode="json") for m in conversation.messages],
        metadata_json=conversation.metadata,
        violations=violation_dicts,
        risk_score=score,
        risk_category=risk,
        invariant_results=invariants,
        processing_ms=(analyzed_at - started).total_seconds() * 1000,
        analyzed_at=analyzed_at,
    )
    db.add(row)
    if violation_dicts:
        db.add_all([ViolationRecord(**vd) for vd in violation_dicts])
    expected = conversation.metadata.get("expected_violations")
    if expected is not None:
        db.add(EvaluationLabel(call_id=conversation.call_id, expected_violations=expected))
    if commit:
        db.commit()
    return AuditResponse(
        call_id=conversation.call_id,
        status="flagged" if violations else "passed",
        risk_score=score,
        risk_category=risk,
        violations=violations,
        invariant_results=invariants,
        analyzed_at=analyzed_at,
    )


def create_audit(conversation: ConversationIn, db: Session, *, commit=True):
    with WRITE_LOCK:
        return _create_audit(conversation, db, commit=commit)


def process_batch(conversations: list[ConversationIn], db: Session):
    with WRITE_LOCK:
        ids = [item.call_id for item in conversations]
        if len(ids) != len(set(ids)):
            raise DuplicateCallError("batch contains repeated call_id values")
        existing = set()
        for start in range(0, len(ids), _ID_CHUNK_SIZE):
            chunk = ids[start:start + _ID_CHUNK_SIZE]
            existing.update(db.scalars(select(Audit.call_id).where(Audit.call_id.in_(chunk))).all())
        if existing:
            raise DuplicateCallError(", ".join(sorted(existing)[:10]))
        try:
            results = [_create_audit(item, db, commit=False, unique_prevalidated=True) for item in conversations]
            db.commit()
        except Exception:
            db.rollback()
            raise
    return {
        "processed": len(results),
        "violation_count": sum(len(item.violations) for item in results),
        "results": results,
    }

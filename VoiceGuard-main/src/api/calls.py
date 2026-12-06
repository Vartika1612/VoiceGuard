from fastapi import APIRouter,Depends,HTTPException,Query,UploadFile,File
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError,SQLAlchemyError
from ..config import MAX_UPLOAD_BYTES
from ..database import get_db
from ..schemas import ConversationIn,BatchIn,AuditResponse
from ..models import Audit
from ..services.ingestion import create_audit,process_batch,DuplicateCallError
from ..utils.file_upload import parse_conversation_file
from sqlalchemy import select

router=APIRouter(tags=["calls"])
def translate_db_error(exc):
    if isinstance(exc,IntegrityError): raise HTTPException(409,"A duplicate call or violation identifier was rejected") from exc
    if isinstance(exc,SQLAlchemyError): raise HTTPException(503,"Database transaction failed; the operation was rolled back") from exc

@router.post("/conversations",response_model=AuditResponse,status_code=201)
@router.post("/calls",response_model=AuditResponse,status_code=201)
def ingest_one(item:ConversationIn,db:Session=Depends(get_db)):
    try: return create_audit(item,db)
    except DuplicateCallError as exc: db.rollback(); raise HTTPException(409,f"Duplicate call_id: {exc}") from exc
    except (IntegrityError,SQLAlchemyError) as exc: db.rollback(); translate_db_error(exc)
    except Exception: db.rollback(); raise

@router.post("/conversations/batch")
@router.post("/calls/batch")
def ingest_batch(batch:BatchIn,db:Session=Depends(get_db)):
    try: return process_batch(batch.conversations,db)
    except DuplicateCallError as exc: db.rollback(); raise HTTPException(409,f"Duplicate call_id: {exc}") from exc
    except (IntegrityError,SQLAlchemyError) as exc: db.rollback(); translate_db_error(exc)

@router.post("/uploads/{file_type}")
def upload_file(file_type:str,file:UploadFile=File(...),db:Session=Depends(get_db)):
    if file_type not in {"csv","json"}: raise HTTPException(404,"Upload type must be csv or json")
    if not file.filename or not file.filename.lower().endswith("."+file_type): raise HTTPException(415,f"Expected a .{file_type} file")
    items=parse_conversation_file(file.file.read(MAX_UPLOAD_BYTES+1),file.filename)
    try: return process_batch(items,db)
    except DuplicateCallError as exc: db.rollback(); raise HTTPException(409,f"Duplicate call_id: {exc}") from exc
    except (IntegrityError,SQLAlchemyError) as exc: db.rollback(); translate_db_error(exc)

@router.get("/conversations")
@router.get("/calls")
@router.get("/audits")
def list_calls(limit:int=Query(100,ge=1,le=1000),offset:int=Query(0,ge=0),agent_id:str|None=None,risk_level:str|None=None,search:str|None=None,db:Session=Depends(get_db)):
    query=select(Audit).order_by(Audit.timestamp.desc())
    if agent_id: query=query.where(Audit.agent_id==agent_id)
    if risk_level: query=query.where(Audit.risk_category==risk_level.upper())
    if search: query=query.where(Audit.call_id.contains(search))
    return [{"call_id":row.call_id,"agent_id":row.agent_id,"timestamp":row.timestamp,"duration_seconds":row.duration_seconds,"risk_score":row.risk_score,"risk_category":row.risk_category,"violations":row.violations,"invariant_results":row.invariant_results,"analyzed_at":row.analyzed_at} for row in db.scalars(query.offset(offset).limit(limit)).all()]

@router.get("/conversations/{call_id}")
@router.get("/calls/{call_id}")
@router.get("/audits/{call_id}")
def get_call(call_id:str,db:Session=Depends(get_db)):
    row=db.scalar(select(Audit).where(Audit.call_id==call_id))
    if row is None: raise HTTPException(404,"Call not found")
    return {"call_id":row.call_id,"agent_id":row.agent_id,"customer_id":row.customer_id,"timestamp":row.timestamp,"duration_seconds":row.duration_seconds,"messages":row.messages,"metadata":row.metadata_json,"risk_score":row.risk_score,"risk_category":row.risk_category,"violations":row.violations,"invariant_results":row.invariant_results,"processing_ms":row.processing_ms}

from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Audit,ViolationRecord

router=APIRouter(tags=["violations"])
@router.get("/violations")
def list_violations(limit:int=Query(100,ge=1,le=1000),offset:int=Query(0,ge=0),category:str|None=None,severity:str|None=None,call_id:str|None=None,db:Session=Depends(get_db)):
    query=select(ViolationRecord).order_by(ViolationRecord.id.desc())
    if category: query=query.where(ViolationRecord.policy_category==category.upper())
    if severity: query=query.where(ViolationRecord.severity==severity.upper())
    if call_id: query=query.where(ViolationRecord.call_id==call_id)
    rows=db.scalars(query.offset(offset).limit(limit)).all()
    return [{column.name:getattr(row,column.name) for column in ViolationRecord.__table__.columns} for row in rows]

@router.get("/calls/{call_id}/violations")
def call_violations(call_id:str,db:Session=Depends(get_db)):
    if db.scalar(select(Audit.id).where(Audit.call_id==call_id)) is None: raise HTTPException(404,"Call not found")
    rows=db.scalars(select(ViolationRecord).where(ViolationRecord.call_id==call_id).order_by(ViolationRecord.id)).all()
    return [{column.name:getattr(row,column.name) for column in ViolationRecord.__table__.columns} for row in rows]

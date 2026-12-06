from fastapi import APIRouter,Depends,Query,Response
from sqlalchemy.orm import Session
from ..database import get_db
from ..analytics.service import overview,trend_data,agent_stats,violation_report
router=APIRouter(tags=["analytics"])
@router.get("/analytics")
@router.get("/analytics/overview")
def get_overview(db:Session=Depends(get_db)): return overview(db)
@router.get("/analytics/trends")
def get_trends(db:Session=Depends(get_db)): return trend_data(db)
@router.get("/agents")
def get_agents(limit:int=Query(100,ge=1,le=1000),offset:int=Query(0,ge=0),db:Session=Depends(get_db)):
    return agent_stats(db,limit,offset)
@router.get("/export.csv")
def export_csv(db:Session=Depends(get_db)):
    return Response(violation_report(db),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=voiceguard-violations.csv"})

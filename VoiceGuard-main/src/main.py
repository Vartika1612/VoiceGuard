from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .config import CORS_ORIGINS
from .database import init_db
from .services.bootstrap import seed_sample_data
from .api import calls,violations,analytics,policies,system

@asynccontextmanager
async def lifespan(_app):
    init_db()
    seed_sample_data()
    yield

app=FastAPI(title="VoiceGuard",version="3.0.0",description="Explainable AI voice agent policy and invariant monitoring",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=CORS_ORIGINS,allow_credentials=False,allow_methods=["GET","POST","PUT","OPTIONS"],allow_headers=["*"])
for api in (calls.router,violations.router,analytics.router,policies.router,system.router):
    app.include_router(api,prefix="/api/v1")
@app.get("/health",tags=["system"])
def root_health(): return {"status":"ok","service":"voiceguard"}

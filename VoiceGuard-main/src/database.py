from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import sessionmaker
from .config import DATABASE_URL
from .models import Base

connect_args = {"check_same_thread": False, "timeout": 30} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)

if DATABASE_URL.startswith("sqlite") and ":memory:" not in DATABASE_URL:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db():
    Base.metadata.create_all(engine)
    if not DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as connection:
        columns = {column["name"] for column in inspect(engine).get_columns("audits")}
        additions = {
            "violations": "JSON NOT NULL DEFAULT '[]'",
            "risk_category": "VARCHAR(32) NOT NULL DEFAULT 'SAFE'",
            "invariant_results": "JSON NOT NULL DEFAULT '[]'",
            "processing_ms": "FLOAT NOT NULL DEFAULT 0",
        }
        for name, sql_type in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE audits ADD COLUMN {name} {sql_type}"))


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

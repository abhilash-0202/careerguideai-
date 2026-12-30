import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

load_dotenv()

# CareerGuide uses MySQL as its persistent application database.
# Do not silently fall back to SQLite: that can make local accounts/profiles
# appear to disappear when the backend is restarted from another environment.
DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip()
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not configured. CareerGuide requires MySQL. "
        "Set DATABASE_URL, for example: "
        "mysql+pymysql://root:YOUR_PASSWORD@127.0.0.1:3306/cts_careerguide"
    )

# Accept the shorter mysql:// form and normalize it to the PyMySQL driver.
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

if not DATABASE_URL.startswith("mysql+pymysql://"):
    raise RuntimeError(
        "CareerGuide requires a MySQL DATABASE_URL using PyMySQL. "
        "Example: mysql+pymysql://root:YOUR_PASSWORD@127.0.0.1:3306/cts_careerguide"
    )

# Never print the connection string because it can contain credentials.
print("[CareerGuide] Database backend: MySQL (PyMySQL)")

engine_kwargs = {
    "pool_pre_ping": True,
    "pool_recycle": 1800,
}

# Aiven requires TLS. SQLAlchemy/PyMySQL uses ssl_check_hostname
# rather than the MySQL CLI-style ssl-mode parameter.
if "ssl-mode=REQUIRED" in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("ssl-mode=REQUIRED", "ssl_check_hostname=false")

engine = create_engine(
    DATABASE_URL,
    **engine_kwargs,
)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

def init_db():
    from app.models import User, UserProfileRecord, ChatSessionRecord, ChatMessageRecord, CareerRecord
    Base.metadata.create_all(bind=engine)

    # Add new chat pinning column to existing MySQL databases.
    from sqlalchemy import inspect, text
    inspector = inspect(engine)
    if 'chat_sessions' in inspector.get_table_names():
        columns = {c['name'] for c in inspector.get_columns('chat_sessions')}
        if 'is_pinned' not in columns:
            with engine.begin() as conn:
                conn.execute(text(
                    'ALTER TABLE chat_sessions ADD COLUMN is_pinned INTEGER NOT NULL DEFAULT 0'
                ))

    # Seed the structured career dataset once. The JSON file travels with the app,
    # while MySQL provides persistent/queryable career records.
    db = SessionLocal()
    try:
        if db.query(CareerRecord).count() == 0:
            import json
            from pathlib import Path
            kb_path = Path(__file__).resolve().parent / 'knowledge' / 'career_kb.json'
            if kb_path.exists():
                data = json.loads(kb_path.read_text(encoding='utf-8'))
                for career in data.get('careers', []):
                    db.add(CareerRecord(
                        id=career.get('id'),
                        name=career.get('name', 'Career'),
                        category=career.get('category', 'Other'),
                        data=career,
                    ))
                db.commit()
    finally:
        db.close()

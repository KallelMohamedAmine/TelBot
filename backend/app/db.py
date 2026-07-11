from pathlib import Path


from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,sessionmaker

from app.config import settings

class Base(DeclarativeBase):
    pass
def _ensure_sqlite_parent_dir(url:str) ->None:
    if not url.startswith("sqlite:///"):
        return
    
    raw = url.removeprefix("sqlite:///")
    db_path  = Path(raw)
    if not db_path.is_absolute():
        db_path = (Path.cwd()/db_path).resolve()
    db_path.parent.mkdir(parents=True,exist_ok=True)


_ensure_sqlite_parent_dir(settings.DATABASE_URL)


engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread":False},
)
SessionLocal = sessionmaker(bind = engine ,autoflush=False , autocommit = False)

def init_db()->None:
    from sqlalchemy import text

    from app.models import chat  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Existing SQLite DBs won't get new columns from create_all — add pinned if missing
    if settings.DATABASE_URL.startswith("sqlite"):
        with engine.begin() as conn:
            rows = conn.execute(text("PRAGMA table_info(sessions)")).fetchall()
            col_names = {row[1] for row in rows}
            if "pinned" not in col_names:
                conn.execute(
                    text(
                        "ALTER TABLE sessions ADD COLUMN pinned BOOLEAN NOT NULL DEFAULT 0"
                    )
                )
    
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        
        
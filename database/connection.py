import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

default_db = "sqlite:////tmp/supplier_risk.db" if os.getenv("VERCEL") else "sqlite:///./database/supplier_risk.db"
DATABASE_URL = os.getenv("DATABASE_URL", default_db)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from database import models  # noqa: F401
    Base.metadata.create_all(bind=engine)

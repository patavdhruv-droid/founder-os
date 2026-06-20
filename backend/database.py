from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Database URL — SQLite file stored locally
SQLALCHEMY_DATABASE_URL = "sqlite:///./founderos.db"

# Create engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # Required for SQLite
)

# Session factory — creates DB sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class — all DB models will inherit from this
Base = declarative_base()


# Dependency for FastAPI routes
def get_db():
    """
    Opens a fresh DB session for each request.
    Closes it automatically when request finishes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
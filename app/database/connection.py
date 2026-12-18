
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"

# Load environment variables from the project root.
load_dotenv(BASE_DIR / ".env")

DEFAULT_DATABASE_URL = f"sqlite:///{(DATA_DIR / 'statzy.db').as_posix()}"

DATABASE_URL = (
    os.getenv("STATZY_DATABASE_URL", "").strip()
    or DEFAULT_DATABASE_URL
)

if DATABASE_URL.startswith("sqlite:///"):
    database_path = DATABASE_URL.replace("sqlite:///", "", 1)

    if database_path != ":memory:":
        db_path = Path(database_path)

        if not db_path.is_absolute():
            db_path = BASE_DIR / db_path

        db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        DATABASE_URL = f"sqlite:///{db_path.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    connect_args=(
        {"check_same_thread": False}
        if DATABASE_URL.startswith("sqlite")
        else {}
    )
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

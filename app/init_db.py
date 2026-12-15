from app.database.connection import engine, Base
from app import models
from app.logging_config import configure_logging


logger = configure_logging("database")


def initialize_database():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("STATZY database initialized successfully.")
    except Exception:
        logger.exception("Database initialization failed.")
        raise


if __name__ == "__main__":
    initialize_database()

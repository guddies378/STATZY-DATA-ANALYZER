
import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

API_HOST = os.getenv("STATZY_API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("STATZY_API_PORT", "8080"))


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=API_HOST,
        port=API_PORT
    )

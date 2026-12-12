
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

DASHBOARD_HOST = "127.0.0.1"
DASHBOARD_PORT = int(
    os.getenv("STATZY_DASHBOARD_PORT", "8501")
)

DASHBOARD_FILE = (
    PROJECT_ROOT / "app" / "dashboard" / "dashboard.py"
)


if __name__ == "__main__":
    subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(DASHBOARD_FILE),
            f"--server.address={DASHBOARD_HOST}",
            f"--server.port={DASHBOARD_PORT}",
        ],
        cwd=PROJECT_ROOT,
        check=True
    )

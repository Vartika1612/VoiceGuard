from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_URL = os.getenv("VOICEGUARD_DATABASE_URL", "sqlite:///./voiceguard.db")
POLICY_FILE = Path(os.getenv("VOICEGUARD_POLICY_FILE", str(PROJECT_ROOT / "src" / "detection" / "policies.json")))
CORS_ORIGINS = [x.strip() for x in os.getenv("VOICEGUARD_CORS_ORIGINS", "http://localhost:8501,http://localhost:8502,http://127.0.0.1:8501").split(",") if x.strip()]
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_UPLOAD_CALLS = 10_000

"""Settings, read from environment variables (or a local .env file)."""
import os

from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv("DB_NAME") or "sales_sleuth"
CHAT_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL") or "models/gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768
VECTOR_INDEX = "doc_vector_index"
MAX_AGENT_STEPS = 8
RATE_LIMIT_PER_HOUR = int(os.getenv("RATE_LIMIT_PER_HOUR") or 20)

REQUIRED = ("MONGODB_URI", "GOOGLE_API_KEY")


def missing_settings() -> list[str]:
    return [name for name in REQUIRED if not os.getenv(name)]

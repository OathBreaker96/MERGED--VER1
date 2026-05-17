import os

TIJ_AUTH_URL = os.getenv("TIJ_AUTH_URL", "http://localhost:8080").rstrip("/")
TIJ_API_URL  = os.getenv("TIJ_API_URL",  "http://localhost:9000").rstrip("/")

GEMINI_PRO_API_KEY = os.getenv("GEMINI_PRO_API_KEY", "")
GEMINI_MODEL       = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

OLLAMA_URL   = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
PORT      = int(os.getenv("PORT", "8001"))

DB_PATH = os.getenv(
    "TRADING_DB_PATH",
    os.path.join(os.path.dirname(__file__), "data", "trading.db"),
)

MARKET_DATA_TTL = int(os.getenv("MARKET_DATA_TTL", "120"))   # seconds
NEWS_TTL        = int(os.getenv("NEWS_TTL", "300"))           # seconds
ALERT_COOLDOWN  = int(os.getenv("ALERT_COOLDOWN", "14400"))  # 4 hours in seconds

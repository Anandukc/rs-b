"""
Application Configuration
All configurable settings for the Resume Screening Bot.
"""
import os
from dotenv import load_dotenv

load_dotenv()  # Load .env file if present

# ─── Database ────────────────────────────────────────────────────────────────
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "akc2sysit25$")
DB_NAME = os.getenv("DB_NAME", "answer_evaluation")

# ─── Uploads ─────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_MB = 10

# ─── LLM API Keys ───────────────────────────────────────────────────────────
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# ─── ML Models ───────────────────────────────────────────────────────────────
SPACY_MODEL = "en_core_web_sm"
SENTENCE_TRANSFORMER_MODEL = "all-MiniLM-L6-v2"

# ─── Scoring Weights ────────────────────────────────────────────────────────
SKILL_WEIGHT = 0.5
SEMANTIC_WEIGHT = 0.3
RULE_WEIGHT = 0.2

# ─── Status Thresholds ──────────────────────────────────────────────────────
SHORTLIST_THRESHOLD = 60
REVIEW_THRESHOLD = 35

# ─── Session / Auth ─────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "resume-bot-super-secret-key-change-in-production")
SESSION_MAX_AGE = 3600 * 24  # 24 hours

# SKILL_DICTIONARY removed — skills are now extracted by the LLM parser.
# The NLP extractor (fallback only) uses a minimal inline list in extractor.py.

"""Configuration settings for Aster & Row AI Support Agent."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge-base"
DATA_DIR = BASE_DIR / "data"
ORDERS_FILE = DATA_DIR / "orders.json"
EVAL_DIR = BASE_DIR / "evaluation"
VISIBLE_CASES_FILE = EVAL_DIR / "visible-cases.json"
CUSTOM_CASES_FILE = EVAL_DIR / "custom-cases.json"

# Deterministic operational snapshot reference time from orders-data-dictionary.md
SNAPSHOT_AT = os.getenv("SNAPSHOT_AT", "2026-08-15T12:00:00Z")

# LLM Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "local_deterministic").lower()
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# RAG & Retrieval parameters
TOP_K_RETRIEVAL = int(os.getenv("TOP_K_RETRIEVAL", "4"))
MIN_RELEVANCE_SCORE = float(os.getenv("MIN_RELEVANCE_SCORE", "0.08"))

# Observability & Debugging
DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() in ("true", "1", "yes")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

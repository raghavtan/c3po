import os

class Config:
    # General
    PG_DSN = os.getenv("PG_DSN")
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Slack Bot
    SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
    TEAM_CHANNEL = os.getenv("TEAM_CHANNEL")

    # Model Configuration
    MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "gemini")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    # Ingester - General
    FAISS_PATH = os.getenv("FAISS_PATH", "/data/faiss.index")
    FAISS_TMP_PATH = os.getenv("FAISS_TMP_PATH", "/data/faiss_tmp.index")
    EMBEDDINGS_DIR = os.getenv("EMBEDDINGS_DIR", "/data/embeddings")
    LOOKBACK_DAYS = int(os.getenv("LOOKBACK_DAYS", "30"))
    BATCH_SLEEP = float(os.getenv("BATCH_SLEEP", "0.8"))
    INGESTION_QUEUE_NAME = "ingestion_queue"

    # Ingester - Connectors
    GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
    GITHUB_ORGS = os.getenv("GITHUB_ORGS", "")
    GITHUB_REPOS = os.getenv("GITHUB_REPOS", "")
    CONFLUENCE_BASE = os.getenv("CONFLUENCE_BASE")
    CONFLUENCE_API_TOKEN = os.getenv("CONFLUENCE_API_TOKEN")
    CONFLUENCE_USER = os.getenv("CONFLUENCE_USER", "user@example.com")
    STACKOVERFLOW_API_BASE = os.getenv("STACKOVERFLOW_API_BASE")
    STACKOVERFLOW_KEY = os.getenv("STACKOVERFLOW_KEY")
    STACKOVERFLOW_TOKEN = os.getenv("STACKOVERFLOW_TOKEN")

    # Retriever
    TOP_K = int(os.getenv("TOP_K", "12"))

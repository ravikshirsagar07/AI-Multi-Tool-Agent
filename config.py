import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
UPLOADS_DIR = BASE_DIR / "uploads"
ASSETS_DIR = BASE_DIR / "assets"

# Ensure directories exist
DATABASE_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

# Database path
DEFAULT_DB_PATH = DATABASE_DIR / "employees.db"

# API configurations
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# LLM Configurations
DEFAULT_MODEL = "gpt-4o-mini"
AVAILABLE_MODELS = [
    "gpt-4o-mini",
    "gpt-4o",
    "o1-mini"
]
DEFAULT_TEMPERATURE = 0.0

# Logging Configuration
LOG_FILE_PATH = BASE_DIR / "agent.log"

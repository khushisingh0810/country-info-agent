import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("groq_key")
if not GROQ_API_KEY:
    raise RuntimeError("Missing 'groq_key' in .env file")

GROQ_MODEL = "llama-3.3-70b-versatile"

API_BASE_URL = "https://restcountries.com/v3.1/name"
API_TIMEOUT = 10.0
API_MAX_RETRIES = 1

MAX_INPUT_LENGTH = 500

SUPPORTED_FIELDS = [
    "population",
    "capital",
    "currency",
    "languages",
    "region",
    "subregion",
    "area",
    "timezones",
    "flag",
    "borders",
]

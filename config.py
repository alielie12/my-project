import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DATA_DIR = os.path.join(BASE_DIR, "data")
KB_DIR = os.path.join(DATA_DIR, "knowledge_base")
INDEX_FILE = os.path.join(DATA_DIR, "index.json")
DRAFTS_DIR = os.path.join(BASE_DIR, "drafts")


def _real_key(val):
    """过滤占位符 Key，只认可真正的 API Key"""
    if not val:
        return ""
    val = val.strip()
    if "xxx" in val.lower():
        return ""
    return val


DASHSCOPE_API_KEY = _real_key(os.getenv("DASHSCOPE_API_KEY", ""))
DEEPSEEK_API_KEY = _real_key(os.getenv("DEEPSEEK_API_KEY", ""))
DEFAULT_PROVIDER = os.getenv("AI_PROVIDER", "dashscope")

MAX_FILE_SIZE_MB = 10
ALLOWED_EXTENSIONS = {"txt", "md", "pdf"}

os.makedirs(KB_DIR, exist_ok=True)
os.makedirs(DRAFTS_DIR, exist_ok=True)

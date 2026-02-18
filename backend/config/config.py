import os
from pathlib import Path
from dotenv import load_dotenv

# .env(без этого не видит .env)
env_path = Path(__file__).parent.parent / '.env'

if env_path.exists():
    load_dotenv(dotenv_path=env_path)

# GigaChat - сначала из переменных окружения, потом явные значения для теста
GIGA_CHAT_CLIENT_ID = os.getenv("GIGA_CHAT_CLIENT_ID")
GIGA_CHAT_CLIENT_SECRET = os.getenv("GIGA_CHAT_CLIENT_SECRET")
GIGA_CHAT_AUTH_API_URL = os.getenv("GIGA_CHAT_AUTH_API_URL")
GIGA_CHAT_API_CHAT_URL = os.getenv("GIGA_CHAT_API_CHAT_URL")
GIGA_CHAT_SCOPE = os.getenv("GIGA_CHAT_SCOPE")
GIGA_CHAT_API_FILE_URL = os.getenv("GIGA_CHAT_API_FILE_URL")

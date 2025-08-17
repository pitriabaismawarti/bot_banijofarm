import os
from dotenv import load_dotenv

load_dotenv()

# Ambil nilai token dari variabel lingkungan
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

EXPORT_PATH = os.path.join(os.getcwd(), "export")
if not os.path.exists(EXPORT_PATH):
    os.makedirs(EXPORT_PATH)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "banijo_farm")
}
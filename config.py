import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATABASE_URL = os.getenv("DATABASE_URL")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

if not BOT_TOKEN:
    raise SystemExit("❌ BOT_TOKEN не задан")
if not ADMIN_ID:
    raise SystemExit("❌ ADMIN_ID не задан")
if not DATABASE_URL:
    raise SystemExit("❌ DATABASE_URL не задан")
if not WEBHOOK_URL:
    raise SystemExit("❌ WEBHOOK_URL не задан")

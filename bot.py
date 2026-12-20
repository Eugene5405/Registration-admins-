import os

from aiogram import Bot, Dispatcher
from aiogram.types import Update
from aiogram.fsm.storage.memory import MemoryStorage
from fastapi import FastAPI, Request

from config import BOT_TOKEN, WEBHOOK_URL
import db
import handlers
import admin

bot = Bot(BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

app = FastAPI()

@app.on_event("startup")
async def on_startup():
    db.init_db()
    db.seed_channels(os.getenv("CHANNELS", ""))
    db.seed_default_questions()

    handlers.register(dp, bot)
    admin.register(dp, bot)

    full_url = f"{WEBHOOK_URL}/webhook"
    await bot.set_webhook(url=full_url, drop_pending_updates=False)
    print(f"✅ Webhook установлен: {full_url}")

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    update = Update.model_validate(data)
    await dp.feed_update(bot, update)
    return {"ok": True}

@app.get("/health")
async def health():
    return {"status": "ok"}

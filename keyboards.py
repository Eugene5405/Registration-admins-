from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from db import get_channels

def channels_kb():
    rows = get_channels()
    if not rows:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⚠️ Каналы не настроены", callback_data="noop")]
        ])
    kb = [[InlineKeyboardButton(text=name, callback_data=f"ch:{cid}")] for cid, name in rows]
    return InlineKeyboardMarkup(inline_keyboard=kb)

main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 Заполнить анкету")],
        [KeyboardButton(text="✉️ Отправить сообщением")],
        [KeyboardButton(text="🔄 Сменить канал")],
    ],
    resize_keyboard=True
)

cancel_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="❌ Отмена")]],
    resize_keyboard=True
)

admin_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="📋 Все заявки", callback_data="admin:list")],
    [InlineKeyboardButton(text="🗂 По каналам", callback_data="admin:channels")],
    [InlineKeyboardButton(text="📊 Статистика", callback_data="admin:stats")],
])

def app_buttons(app_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Принять", callback_data=f"approve:{app_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{app_id}"),
        ]
    ])

from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from db import get_channels, get_questions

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
    [InlineKeyboardButton(text="📊 Статистика", callback_data="admin:stats")],
    [InlineKeyboardButton(text="📢 Управление каналами", callback_data="admin:channels_manage")],
    [InlineKeyboardButton(text="📝 Управление вопросами", callback_data="admin:questions_manage")],
])

def app_buttons(app_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Принять", callback_data=f"approve:{app_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject:{app_id}"),
        ]
    ])

def channels_manage_kb():
    rows = get_channels()
    kb_list = [[InlineKeyboardButton(text=f"❌ {name}", callback_data=f"delch:{cid}")] for cid, name in rows]
    kb_list.append([InlineKeyboardButton(text="➕ Добавить канал", callback_data="addch")])
    kb_list.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin:back")])
    return InlineKeyboardMarkup(inline_keyboard=kb_list)

def questions_manage_kb():
    rows = get_questions()
    kb_list = [[InlineKeyboardButton(text=f"❌ {text[:40]}", callback_data=f"delq:{qid}")] for qid, text, _ in rows]
    kb_list.append([InlineKeyboardButton(text="➕ Добавить вопрос", callback_data="addq")])
    kb_list.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin:back")])
    return InlineKeyboardMarkup(inline_keyboard=kb_list)

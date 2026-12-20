from aiogram import Bot, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

import db
import keyboards as kb
from config import ADMIN_ID

class AdminStates(StatesGroup):
    add_channel_name = State()
    add_channel_user = State()
    add_question = State()

def register(dp, bot: Bot):
    @dp.message(Command("admin"))
    async def admin_panel(message: Message):
        if message.from_user.id != ADMIN_ID:
            await message.answer("⛔ Доступ запрещён.")
            return
        await message.answer("🛠 <b>Админ-панель</b>", parse_mode="HTML", reply_markup=kb.admin_kb)

    # ---------- Заявки ----------
    @dp.callback_query(F.data == "admin:list")
    async def admin_list(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        rows = db.get_recent_apps(20)
        if not rows:
            await call.message.edit_text("📭 Заявок пока нет.", reply_markup=kb.admin_kb)
            await call.answer()
            return
        text = "📋 <b>Последние заявки:</b>\n\n"
        for r in rows:
            emoji = {"pending": "⏳", "approved": "✅", "rejected": "❌"}.get(r[5], "❓")
            text += f"{emoji} #{r[0]} — {r[1] or 'Без имени'} (@{r[2] or '—'}) | 📢 {r[3] or '—'} | {r[4]}\n"
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=kb.admin_kb)
        await call.answer()

    # ---------- Статистика ----------
    @dp.callback_query(F.data == "admin:stats")
    async def admin_stats(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        by_status, by_channel = db.get_stats()
        total = sum(by_status.values())
        text = (
            f"📊 <b>Статистика</b>\n\n"
            f"Всего: {total}\n"
            f"⏳ Ожидают: {by_status.get('pending', 0)}\n"
            f"✅ Принято: {by_status.get('approved', 0)}\n"
            f"❌ Отклонено: {by_status.get('rejected', 0)}\n\n"
            f"<b>По каналам:</b>\n"
        )
        for name, cnt in by_channel:
            text += f"📢 {name}: {cnt}\n"
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=kb.admin_kb)
        await call.answer()

    # ---------- Управление каналами ----------
    @dp.callback_query(F.data == "admin:channels_manage")
    async def manage_channels(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        await call.message.edit_text(
            "📢 <b>Управление каналами</b>\n\nНажмите ❌ чтобы удалить канал:",
            parse_mode="HTML",
            reply_markup=kb.channels_manage_kb()
        )
        await call.answer()

    @dp.callback_query(F.data == "addch")
    async def add_channel_start(call: CallbackQuery, state: FSMContext):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        await call.message.edit_text("Введите название канала (например: Канал №4):")
        await state.set_state(AdminStates.add_channel_name)
        await call.answer()

    @dp.message(AdminStates.add_channel_name)
    async def add_channel_name(message: Message, state: FSMContext):
        if message.from_user.id != ADMIN_ID:
            return
        await state.update_data(ch_name=message.text.strip())
        await message.answer("Введите @username канала (или «-» если нет):")
        await state.set_state(AdminStates.add_channel_user)

    @dp.message(AdminStates.add_channel_user)
    async def add_channel_user(message: Message, state: FSMContext):
        if message.from_user.id != ADMIN_ID:
            return
        data = await state.get_data()
        username = "" if message.text.strip() == "-" else message.text.strip()
        db.add_channel(data["ch_name"], username)
        await message.answer(
            f"✅ Канал <b>{data['ch_name']}</b> добавлен.",
            parse_mode="HTML",
            reply_markup=kb.admin_kb
        )
        await state.clear()

    @dp.callback_query(F.data.startswith("delch:"))
    async def del_channel(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        cid = int(call.data.split(":")[1])
        db.delete_channel(cid)
        await call.answer("Канал удалён")
        await call.message.edit_text(
            "📢 <b>Управление каналами</b>\n\nНажмите ❌ чтобы удалить канал:",
            parse_mode="HTML",
            reply_markup=kb.channels_manage_kb()
        )

    # ---------- Управление вопросами ----------
    @dp.callback_query(F.data == "admin:questions_manage")
    async def manage_questions(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        await call.message.edit_text(
            "📝 <b>Управление вопросами анкеты</b>\n\nНажмите ❌ чтобы удалить:",
            parse_mode="HTML",
            reply_markup=kb.questions_manage_kb()
        )
        await call.answer()

    @dp.callback_query(F.data == "addq")
    async def add_question_start(call: CallbackQuery, state: FSMContext):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        await call.message.edit_text("Введите текст нового вопроса анкеты:")
        await state.set_state(AdminStates.add_question)
        await call.answer()

    @dp.message(AdminStates.add_question)
    async def add_question_text(message: Message, state: FSMContext):
        if message.from_user.id != ADMIN_ID:
            return
        db.add_question(message.text.strip())
        await message.answer("✅ Вопрос добавлен.", reply_markup=kb.admin_kb)
        await state.clear()

    @dp.callback_query(F.data.startswith("delq:"))
    async def del_question(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        qid = int(call.data.split(":")[1])
        db.delete_question(qid)
        await call.answer("Вопрос удалён")
        await call.message.edit_text(
            "📝 <b>Управление вопросами анкеты</b>\n\nНажмите ❌ чтобы удалить:",
            parse_mode="HTML",
            reply_markup=kb.questions_manage_kb()
        )

    # ---------- Назад ----------
    @dp.callback_query(F.data == "admin:back")
    async def admin_back(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        await call.message.edit_text("🛠 <b>Админ-панель</b>", parse_mode="HTML", reply_markup=kb.admin_kb)
        await call.answer()

    # ---------- Одобрение / отклонение ----------
    @dp.callback_query(F.data.startswith("approve:"))
    async def approve_app(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        app_id = int(call.data.split(":")[1])
        db.update_status(app_id, "approved")
        owner = db.get_app_owner(app_id)
        if owner:
            try:
                await bot.send_message(
                    owner[0],
                    f"🎉 Ваша заявка на канал <b>{owner[1]}</b> одобрена! С вами свяжутся.",
                    parse_mode="HTML"
                )
            except Exception:
                pass
        await call.message.edit_text(f"✅ Заявка #{app_id} одобрена.")
        await call.answer()

    @dp.callback_query(F.data.startswith("reject:"))
    async def reject_app(call: CallbackQuery):
        if call.from_user.id != ADMIN_ID:
            await call.answer("⛔", show_alert=True)
            return
        app_id = int(call.data.split(":")[1])
        db.update_status(app_id, "rejected")
        owner = db.get_app_owner(app_id)
        if owner:
            try:
                await bot.send_message(
                    owner[0],
                    f"😔 К сожалению, ваша заявка на канал <b>{owner[1]}</b> отклонена.",
                    parse_mode="HTML"
                )
            except Exception:
                pass
        await call.message.edit_text(f"❌ Заявка #{app_id} отклонена.")
        await call.answer()

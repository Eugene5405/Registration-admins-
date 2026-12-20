from datetime import datetime
from aiogram import Bot, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import db
import keyboards as kb
from config import ADMIN_ID

class Form(StatesGroup):
    answering = State()

class FreeText(StatesGroup):
    waiting = State()

def register(dp, bot: Bot):
    @dp.message(CommandStart())
    async def start(message: Message, state: FSMContext):
        await state.clear()
        await message.answer(
            "👋 Привет! Выберите канал, на который хотите подать заявку:",
            reply_markup=kb.channels_kb()
        )

    @dp.callback_query(F.data == "noop")
    async def noop(call: CallbackQuery):
        await call.answer("Каналы ещё не настроены админом.", show_alert=True)

    @dp.callback_query(F.data.startswith("ch:"))
    async def choose_channel(call: CallbackQuery, state: FSMContext):
        cid = int(call.data.split(":")[1])
        row = db.get_channel(cid)
        if not row:
            await call.answer("Канал не найден", show_alert=True)
            return
        await state.update_data(channel_id=cid, channel_name=row[0])
        await call.message.edit_text(
            f"✅ Выбран канал: <b>{row[0]}</b>\n\nВыберите способ подачи заявки:",
            parse_mode="HTML"
        )
        await call.message.answer("Меню:", reply_markup=kb.main_kb)
        await call.answer()

    @dp.message(F.text == "🔄 Сменить канал")
    async def change_channel(message: Message, state: FSMContext):
        await state.clear()
        await message.answer("Выберите канал:", reply_markup=kb.channels_kb())

    @dp.message(F.text == "❌ Отмена")
    async def cancel(message: Message, state: FSMContext):
        await state.clear()
        await message.answer("Отменено. Выберите действие:", reply_markup=kb.main_kb)

    async def require_channel(message: Message, state: FSMContext) -> bool:
        data = await state.get_data()
        if not data.get("channel_id"):
            await message.answer("⚠️ Сначала выберите канал: /start")
            return False
        return True

    # --- Динамическая анкета ---
    @dp.message(F.text == "📝 Заполнить анкету")
    async def start_form(message: Message, state: FSMContext):
        if not await require_channel(message, state):
            return
        questions = db.get_questions()
        if not questions:
            await message.answer("⚠️ Вопросы анкеты ещё не настроены админом.")
            return
        await state.update_data(q_index=0, answers=[])
        await state.set_state(Form.answering)
        await message.answer(
            f"1/{len(questions)}. {questions[0][1]}",
            reply_markup=kb.cancel_kb
        )

    @dp.message(Form.answering)
    async def answer_question(message: Message, state: FSMContext):
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("Отменено.", reply_markup=kb.main_kb)
            return

        data = await state.get_data()
        questions = db.get_questions()
        idx = data.get("q_index", 0)
        answers = data.get("answers", [])
        answers.append((questions[idx][1], message.text))
        idx += 1

        if idx < len(questions):
            await state.update_data(q_index=idx, answers=answers)
            await message.answer(f"{idx + 1}/{len(questions)}. {questions[idx][1]}")
            return

        await state.update_data(answers=answers)
        await finish_form(message, state)

    async def finish_form(message: Message, state: FSMContext):
        data = await state.get_data()
        user = message.from_user
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        answers = data.get("answers", [])
        name = answers[0][1] if answers else user.full_name

        app_id = db.insert_app(
            user.id, user.username, data["channel_id"], data["channel_name"],
            name, "form", now
        )
        for q_text, ans in answers:
            db.add_answer(app_id, q_text, ans)

        lines = "\n".join([f"• <b>{q}</b>: {a}" for q, a in answers])
        await bot.send_message(
            ADMIN_ID,
            f"📥 <b>Новая заявка #{app_id}</b> (анкета)\n"
            f"📢 Канал: <b>{data['channel_name']}</b>\n\n"
            f"👤 {name} (@{user.username or 'нет'})\n"
            f"🆔 <code>{user.id}</code>\n\n"
            f"{lines}",
            parse_mode="HTML",
            reply_markup=kb.app_buttons(app_id)
        )
        await message.answer("✅ Заявка отправлена! Ожидайте ответа.", reply_markup=kb.main_kb)
        await state.clear()

    # --- Свободное сообщение ---
    @dp.message(F.text == "✉️ Отправить сообщением")
    async def start_free(message: Message, state: FSMContext):
        if not await require_channel(message, state):
            return
        await message.answer(
            "Напишите всё, что хотите сообщить о себе. Одним сообщением.",
            reply_markup=kb.cancel_kb
        )
        await state.set_state(FreeText.waiting)

    @dp.message(FreeText.waiting)
    async def free_text(message: Message, state: FSMContext):
        data = await state.get_data()
        if not data.get("channel_id"):
            await message.answer("⚠️ Сначала выберите канал: /start")
            await state.clear()
            return
        user = message.from_user
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        app_id = db.insert_app(
            user.id, user.username, data["channel_id"], data["channel_name"],
            user.full_name, "message", now
        )
        db.add_answer(app_id, "Сообщение", message.text)
        await bot.send_message(
            ADMIN_ID,
            f"📥 <b>Новая заявка #{app_id}</b> (сообщение)\n"
            f"📢 Канал: <b>{data['channel_name']}</b>\n\n"
            f"👤 {user.full_name} (@{user.username or 'нет'})\n"
            f"🆔 <code>{user.id}</code>\n\n"
            f"💬 {message.text}",
            parse_mode="HTML",
            reply_markup=kb.app_buttons(app_id)
        )
        await message.answer("✅ Сообщение отправлено! Ожидайте ответа.", reply_markup=kb.main_kb)
        await state.clear()

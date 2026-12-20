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
    name = State()
    age = State()
    experience = State()
    link = State()
    time = State()
    reason = State()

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

    @dp.message(F.text == "📝 Заполнить анкету")
    async def start_form(message: Message, state: FSMContext):
        if not await require_channel(message, state):
            return
        await message.answer("1️⃣ Как вас зовут?", reply_markup=kb.cancel_kb)
        await state.set_state(Form.name)

    @dp.message(Form.name)
    async def form_name(message: Message, state: FSMContext):
        await state.update_data(name=message.text)
        await message.answer("2️⃣ Сколько вам лет?")
        await state.set_state(Form.age)

    @dp.message(Form.age)
    async def form_age(message: Message, state: FSMContext):
        await state.update_data(age=message.text)
        await message.answer("3️⃣ Есть ли опыт администрирования? Расскажите.")
        await state.set_state(Form.experience)

    @dp.message(Form.experience)
    async def form_exp(message: Message, state: FSMContext):
        await state.update_data(experience=message.text)
        await message.answer("4️⃣ Ссылка на профиль/канал (если есть).")
        await state.set_state(Form.link)

    @dp.message(Form.link)
    async def form_link(message: Message, state: FSMContext):
        await state.update_data(link=message.text)
        await message.answer("5️⃣ Сколько времени в день готовы уделять?")
        await state.set_state(Form.time)

    @dp.message(Form.time)
    async def form_time(message: Message, state: FSMContext):
        await state.update_data(time=message.text)
        await message.answer("6️⃣ Почему хотите стать админом именно этого канала?")
        await state.set_state(Form.reason)

    @dp.message(Form.reason)
    async def form_reason(message: Message, state: FSMContext):
        await state.update_data(reason=message.text)
        data = await state.get_data()
        user = message.from_user
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        app_id = db.insert_app(
            user.id, user.username, data["channel_id"], data["channel_name"],
            data["name"], data["age"], data["experience"], data["link"],
            data["time"], data["reason"], "form", now
        )

        await bot.send_message(
            ADMIN_ID,
            f"📥 <b>Новая заявка #{app_id}</b> (анкета)\n"
            f"📢 Канал: <b>{data['channel_name']}</b>\n\n"
            f"👤 {data['name']} (@{user.username or 'нет'})\n"
            f"🆔 <code>{user.id}</code>\n"
            f"🎂 {data['age']} лет\n"
            f"💼 {data['experience']}\n"
            f"🔗 {data['link']}\n"
            f"⏰ {data['time']}\n"
            f"💬 {data['reason']}",
            parse_mode="HTML",
            reply_markup=kb.app_buttons(app_id)
        )

        await message.answer("✅ Заявка отправлена! Ожидайте ответа.", reply_markup=kb.main_kb)
        await state.clear()

    @dp.message(F.text == "✉️ Отправить сообщением")
    async def start_free(message: Message, state: FSMContext):
        if not await require_channel(message, state):
            return
        await message.answer(
            "Напишите всё, что хотите сообщить о себе (имя, опыт, ссылки, почему хотите).\n"
            "Одним сообщением.",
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
            user.full_name, None, None, None, None, message.text, "message", now
        )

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

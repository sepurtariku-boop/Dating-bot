import asyncio
import os
import sqlite3
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

db = sqlite3.connect("dating.db", check_same_thread=False)
db.execute(
    "CREATE TABLE IF NOT EXISTS users ("
    "id INTEGER PRIMARY KEY, lang TEXT, name TEXT, age INT, "
    "gender TEXT, region TEXT, country TEXT, goal TEXT, photo TEXT, vip INT DEFAULT 0)"
)
db.execute("CREATE TABLE IF NOT EXISTS likes (a INT, b INT, PRIMARY KEY (a, b))")
db.commit()

TEXTS = {
    "om": {
        "name": "Baga nagaan dhufte! Maqaa kee barreessi:",
        "age": "Umurii kee barreessi (fkn: 24):",
        "bad_age": "Lakkoofsa qofa barreessi (fkn: 24):",
        "gender": "Saala kee filadhu:",
        "g_opts": ["Dhiira", "Dubartii"],
        "region": "Bakka jirtu filadhu:",
        "country": "Biyya fi magaalaa jirtu barreessi (fkn: Ethiopia - Robe):",
        "goal": "Kaayyoo kee barreessi (fkn: Gaa'ela dhugaa):",
        "photo": "Suuraa kee tokko ergi:",
        "done": "Galmeen xumurameera! Namoota ilaaluuf /browse tuqi, VIP argachuuf /vip tuqi.",
        "empty": "Ammaaf namni biroo hin galmoofne. Hiriyyoota keetiif qoodi!",
        "like": "❤️ Jaalladhu",
        "next": "➡️ Itti aanu",
        "match": "🎉 Match taataniittu! Wal qunnamaa.",
        "liked": "Jaallatteetta! Yoo isaanis si jaallatan siif beeksifama.",
        "vip": (
            "⭐ Tajaajila VIP (Guyyaa 30)\n"
            "• Biyya keessaa: Qarshii 150\n"
            "• Diaspora: $5\n"
            "• Telebirr: 0917304191 (Sepur Tariku)\n\n"
            "Erga kaffaltee booda suuraa nagahee (screenshot) asitti ergi:"
        ),
        "vip_sent": "Nagaheen ergameera! Admin yeroo mirkaneessu siif banama.",
        "vip_ok": "🎉 VIP guyyaa {days} siif banameera!",
    },
    "en": {
        "name": "Welcome! Enter your name:",
        "age": "Enter your age (e.g. 24):",
        "bad_age": "Please enter numbers only (e.g. 24):",
        "gender": "Select your gender:",
        "g_opts": ["Male", "Female"],
        "region": "Select your location:",
        "country": "Enter your country & city (e.g. USA - Minnesota):",
        "goal": "What is your goal? (e.g. Serious marriage):",
        "photo": "Send one photo of yourself:",
        "done": "Registration complete! Tap /browse to meet people or /vip for VIP.",
        "empty": "No other profiles yet. Share the bot with your friends!",
        "like": "❤️ Like",
        "next": "➡️ Next",
        "match": "🎉 It's a Match! You both liked each other.",
        "liked": "Liked! You will be notified if they like you back.",
        "vip": (
            "⭐ VIP Membership (30 Days)\n"
            "• Ethiopia: 150 ETB\n"
            "• Diaspora: $5\n"
            "• Telebirr: 0917304191 (Sepur Tariku)\n\n"
            "After payment, send your receipt screenshot here:"
        ),
        "vip_sent": "Receipt sent! Your VIP will be activated once verified.",
        "vip_ok": "🎉 Your VIP for {days} days is now active!",
    },
}

def get_lang(uid: int) -> str:
    row = db.execute("SELECT lang FROM users WHERE id=?", (uid,)).fetchone()
    return row[0] if row and row[0] in TEXTS else "om"

class Form(StatesGroup):
    lang = State()
    name = State()
    age = State()
    gender = State()
    region = State()
    country = State()
    goal = State()
    photo = State()
    receipt = State()

dp = Dispatcher()

@dp.message(Command("start"))
async def cmd_start(msg: Message, state: FSMContext):
    await state.clear()
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Afaan Oromoo"), KeyboardButton(text="English")]],
        resize_keyboard=True,
    )
    await msg.answer("Afaan filadhu / Choose your language:", reply_markup=kb)
    await state.set_state(Form.lang)

@dp.message(Form.lang)
async def step_lang(msg: Message, state: FSMContext):
    lang = "en" if "en" in (msg.text or "").lower() else "om"
    await state.update_data(lang=lang)
    await msg.answer(TEXTS[lang]["name"], reply_markup=ReplyKeyboardRemove())
    await state.set_state(Form.name)

@dp.message(Form.name)
async def step_name(msg: Message, state: FSMContext):
    lang = (await state.get_data())["lang"]
    await state.update_data(name=(msg.text or "").strip())
    await msg.answer(TEXTS[lang]["age"])
    await state.set_state(Form.age)

@dp.message(Form.age)
async def step_age(msg: Message, state: FSMContext):
    lang = (await state.get_data())["lang"]
    if not (msg.text or "").isdigit():
        return await msg.answer(TEXTS[lang]["bad_age"])
    await state.update_data(age=int(msg.text))
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=x) for x in TEXTS[lang]["g_opts"]]],
        resize_keyboard=True,
    )
    await msg.answer(TEXTS[lang]["gender"], reply_markup=kb)
    await state.set_state(Form.gender)

@dp.message(Form.gender)
async def step_gender(msg: Message, state: FSMContext):
    lang = (await state.get_data())["lang"]
    await state.update_data(gender=(msg.text or "").strip())
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="ETHIOPIA"), KeyboardButton(text="DIASPORA")]],
        resize_keyboard=True,
    )
    await msg.answer(TEXTS[lang]["region"], reply_markup=kb)
    await state.set_state(Form.region)

@dp.message(Form.region)
async def step_region(msg: Message, state: FSMContext):
    lang = (await state.get_data())["lang"]
    await state.update_data(region=(msg.text or "").strip())
    await msg.answer(TEXTS[lang]["country"], reply_markup=ReplyKeyboardRemove())
    await state.set_state(Form.country)

@dp.message(Form.country)
async def step_country(msg: Message, state: FSMContext):
    lang = (await state.get_data())["lang"]
    await state.update_data(country=(msg.text or "").strip())
    await msg.answer(TEXTS[lang]["goal"])
    await state.set_state(Form.goal)

@dp.message(Form.goal)
async def step_goal(msg: Message, state: FSMContext):
    lang = (await state.get_data())["lang"]
    await state.update_data(goal=(msg.text or "").strip())
    await msg.answer(TEXTS[lang]["photo"])
    await state.set_state(Form.photo)

@dp.message(Form.photo, F.photo)
async def step_photo(msg: Message, state: FSMContext):
    d = await state.get_data()
    db.execute(
        "REPLACE INTO users (id, lang, name, age, gender, region, country, goal, photo) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            msg.from_user.id,
            d["lang"],
            d["name"],
            d["age"],
            d["gender"],
            d["region"],
            d["country"],
            
            d["goal"],
            msg.photo[-1].file_id,
        ),
    )
    db.commit()
    await state.clear()
    await msg.answer(TEXTS[d["lang"]]["done"])

async def show_profile(msg: Message, viewer_id: int):
    lang = get_lang(viewer_id)
    row = db.execute(
        "SELECT id, name, age, gender, region, country, goal, photo "
        "FROM users WHERE id != ? ORDER BY RANDOM() LIMIT 1",
        (viewer_id,),
    ).fetchone()
    if not row:
        return await msg.answer(TEXTS[lang]["empty"])
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text=TEXTS[lang]["like"], callback_data=f"like:{row[0]}"),
            InlineKeyboardButton(text=TEXTS[lang]["next"], callback_data="next"),
        ]]
    )
    await msg.answer_photo(
        row[7],
        caption=f"{row[1]}, {row[2]} ({row[3]})\n📍 {row[4]} - {row[5]}\n🎯 {row[6]}",
        reply_markup=kb,
    )

@dp.message(Command("browse"))
async def cmd_browse(msg: Message):
    await show_profile(msg, msg.from_user.id)

@dp.callback_query(F.data == "next")
async def cb_next(cb: CallbackQuery):
    await cb.answer()
    await show_profile(cb.message, cb.from_user.id)

@dp.callback_query(F.data.startswith("like:"))
async def cb_like(cb: CallbackQuery):
    lang = get_lang(cb.from_user.id)
    target_id = int(cb.data.split(":")[1])
    db.execute("INSERT OR IGNORE INTO likes VALUES (?, ?)", (cb.from_user.id, target_id))
    db.commit()
    if db.execute("SELECT 1 FROM likes WHERE a=? AND b=?", (target_id, cb.from_user.id)).fetchone():
        await cb.message.answer(TEXTS[lang]["match"])
        await cb.bot.send_message(target_id, TEXTS[get_lang(target_id)]["match"])
    else:
        await cb.answer(TEXTS[lang]["liked"], show_alert=True)

@dp.message(Command("vip"))
async def cmd_vip(msg: Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    await msg.answer(TEXTS[lang]["vip"])
    await state.set_state(Form.receipt)

@dp.message(Form.receipt, F.photo)
async def step_receipt(msg: Message, state: FSMContext):
    lang = get_lang(msg.from_user.id)
    await state.clear()
    await msg.bot.send_photo(
        ADMIN_ID,
        msg.photo[-1].file_id,
        caption=f"Kaffaltii VIP: /approve {msg.from_user.id} 30",
    )
    await msg.answer(TEXTS[lang]["vip_sent"])

@dp.message(Command("approve"))
async def cmd_approve(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        return
    parts = (msg.text or "").split()
    if len(parts) < 3:
        return await msg.answer("Akkasitti barreessi: /approve USER_ID 30")
    uid, days = int(parts[1]), int(parts[2])
    db.execute("UPDATE users SET vip = strftime('%s','now') + ? * 86400 WHERE id = ?", (days, uid))
    db.commit()
    await msg.answer(f"VIP guyyaa {days} fayyadamaa {uid} tiif banameera.")
    await msg.bot.send_message(uid, TEXTS[get_lang(uid)]["vip_ok"].format(days=days))

async def main():
    await dp.start_polling(Bot(BOT_TOKEN))

if __name__ == "__main__":
    asyncio.run(main())

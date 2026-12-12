from aiogram.client.session.aiohttp import AiohttpSession
import asyncio, os, sqlite3
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
TELEBIRR_NO = "0917304191"

db = sqlite3.connect("dating.db")
db.execute("""CREATE TABLE IF NOT EXISTS users(
  tg_id INTEGER PRIMARY KEY, name TEXT, age INTEGER, gender TEXT,
  region TEXT, country TEXT, goal TEXT, photo_id TEXT, vip_until TEXT)""")
db.execute("""CREATE TABLE IF NOT EXISTS likes(
  from_id INTEGER, to_id INTEGER, PRIMARY KEY(from_id, to_id))""")
db.commit()

class Reg(StatesGroup):
    name, age, gender, region, country, goal, photo = [State() for _ in range(7)]

dp = Dispatcher()

def is_vip(uid: int) -> bool:
    row = db.execute("SELECT vip_until FROM users WHERE tg_id=?", (uid,)).fetchone()
    return bool(row and row[0] and row[0] >= datetime.utcnow().date().isoformat())

@dp.message(Command("start"))
async def start(m: Message, state: FSMContext):
    await state.set_state(Reg.name)
    await m.answer("Baga nagaan dhufte. Maqaa kee barreessi:")

@dp.message(Reg.name)
async def s_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text.strip())
    await state.set_state(Reg.age)
    await m.answer("Umurii kee (18+):")

@dp.message(Reg.age)
async def s_age(m: Message, state: FSMContext):
    if not m.text.isdigit() or int(m.text) < 18:
        return await m.answer("Umurii sirrii 18 ol galchi.")
    await state.update_data(age=int(m.text))
    await state.set_state(Reg.gender)
    await m.answer("Saala kee barreessi (Dhiira / Dubartii):")

@dp.message(Reg.gender)
async def s_gender(m: Message, state: FSMContext):
    await state.update_data(gender=m.text.strip())
    await state.set_state(Reg.region)
    await m.answer("Bakka jirtu: ETHIOPIA moo DIASPORA?")

@dp.message(Reg.region)
async def s_region(m: Message, state: FSMContext):
    reg = "DIASPORA" if "DIA" in m.text.upper() else "ETHIOPIA"
    await state.update_data(region=reg)
    await state.set_state(Reg.country)
    await m.answer("Biyya fi magaalaa (fkn: Ethiopia - Robe ykn USA - MN):")

@dp.message(Reg.country)
async def s_country(m: Message, state: FSMContext):
    await state.update_data(country=m.text.strip())
    await state.set_state(Reg.goal)
    await m.answer("Kaayyoo kee (fkn: Gaa'ela):")

@dp.message(Reg.goal)
async def s_goal(m: Message, state: FSMContext):
    await state.update_data(goal=m.text.strip())
    await state.set_state(Reg.photo)
    await m.answer("Suuraa kee 1 ergi:")

@dp.message(Reg.photo, F.photo)
async def s_photo(m: Message, state: FSMContext):
    d = await state.get_data()
    db.execute("REPLACE INTO users VALUES (?,?,?,?,?,?,?,?,NULL)", (
        m.from_user.id, d["name"], d["age"], d["gender"],
        d["region"], d["country"], d["goal"], m.photo[-1].file_id
    ))
    db.commit()
    await state.clear()
    await m.answer("Galmaa'eera. /browse tuqi; VIP argachuuf /vip tuqi.")

@dp.message(Command("browse"))
async def browse(m: Message):
    me = db.execute("SELECT region FROM users WHERE tg_id=?", (m.from_user.id,)).fetchone()
    if not me:
        return await m.answer("Jalqaba /start tuqi.")
    target_region = "DIASPORA" if me[0] == "ETHIOPIA" else "ETHIOPIA"
    row = db.execute("""SELECT tg_id, name, age, country, goal, photo_id FROM users
        WHERE tg_id != ? AND region = ?
        AND tg_id NOT IN (SELECT to_id FROM likes WHERE from_id = ?) LIMIT 1""",
        (m.from_user.id, target_region, m.from_user.id)).fetchone()
    if not row:
        return await m.answer("Ammaaf profile haaraan hin jiru.")
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Like", callback_data=f"like:{row[0]}"),
        InlineKeyboardButton(text="Report", callback_data=f"rep:{row[0]}")
    ]])
    await m.answer_photo(row[5], caption=f"{row[1]}, {row[2]}\n{row[3]} | {row[4]}", reply_markup=kb)

@dp.callback_query(F.data.startswith("like:"))
async def on_like(c: CallbackQuery):
    to_id = int(c.data.split(":")[1])
    db.execute("INSERT OR IGNORE INTO likes VALUES (?,?)", (c.from_user.id, to_id))
    db.commit()
    mutual = db.execute("SELECT 1 FROM likes WHERE from_id=? AND to_id=?", (to_id, c.from_user.id)).fetchone()
    if mutual:
        await c.message.answer("Wal-jaallattan (Match)! Amma dubbachuu dandeessu.")
        await c.bot.send_message(to_id, "Match haaraa argatte! /browse ilaali.")
    else:
        await c.message.answer("Ergameera. /browse itti fufi.")
    await c.answer()

@dp.callback_query(F.data.startswith("rep:"))
async def on_rep(c: CallbackQuery):
    await c.bot.send_message(ADMIN_ID, f"Report: {c.from_user.id} -> {c.data.split(':')[1]}")
    await c.answer("Gabaafameera.", show_alert=True)

@dp.message(Command("vip"))
async def vip(m: Message):
    await m.answer(
        f"VIP ji'a 1: Telebirr {TELEBIRR_NO} irratti kaffali.\n"
        f"ID kee: {m.from_user.id}\nNagahee/lakkoofsa transaction asitti ergi."
    )

@dp.message(F.text.regexp(r"^[A-Z0-9]{8,20}$"))
async def receipt(m: Message):
    await m.bot.send_message(ADMIN_ID, f"Telebirr? user={m.from_user.id} ref={m.text}\n/approve {m.from_user.id} 30")
    await m.answer("Nagaheen ergameera; mirkaneessa eegi.")

@dp.message(Command("approve"))
async def approve(m: Message):
    if m.from_user.id != ADMIN_ID:
        return
    _, uid, days = m.text.split()
    until = (datetime.utcnow().date() + timedelta(days=int(days))).isoformat()
    db.execute("UPDATE users SET vip_until=? WHERE tg_id=?", (until, int(uid)))
    db.commit()
    await m.bot.send_message(int(uid), f"VIP kee hanga {until} banameera.")
    await m.answer("OK")

async def main():
    await dp.start_pollingBot(BOT_TOKEN, session=AiohttpSession(proxy="http://proxy.server:3128"))


asyncio.run(main())

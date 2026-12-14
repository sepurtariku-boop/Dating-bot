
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
        await 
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

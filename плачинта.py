import asyncio
import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

import os

TOKEN = os.getenv("8449080148:AAGWRMo4RArzj4NJxjhQdHYo03dGTB-zvRQ")

DB = "game.db"


# ---------------- DATABASE ----------------

async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            pula INTEGER DEFAULT 0,
            clicks INTEGER DEFAULT 0,
            porkule INTEGER DEFAULT 0,
            placinde INTEGER DEFAULT 0,
            vip INTEGER DEFAULT 0
        )
        """)
        await db.commit()


async def get_user(user_id, username):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        user = await cur.fetchone()

        if not user:
            await db.execute(
                "INSERT INTO users (user_id, username) VALUES (?, ?)",
                (user_id, username)
            )
            await db.commit()

        cur = await db.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        return await cur.fetchone()


async def update_user(field, value, user_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute(f"UPDATE users SET {field}=? WHERE user_id=?", (value, user_id))
        await db.commit()


# ---------------- GAME LOGIC ----------------

def income(porkule, placinde):
    return 1 + porkule * 1 + placinde * 5


# ---------------- KEYBOARDS ----------------

def menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🖱 Кликер", callback_data="click")
    kb.button(text="🛒 Магазин", callback_data="shop")
    kb.button(text="👤 Профиль", callback_data="profile")
    kb.adjust(1)
    return kb.as_markup()


def shop_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🐷 Поркуле (100)", callback_data="buy_porkule")
    kb.button(text="🥟 Плэчиндэ (1000)", callback_data="buy_placinde")
    kb.button(text="⭐ VIP (25000)", callback_data="buy_vip")
    kb.button(text="⬅ Назад", callback_data="menu")
    kb.adjust(1)
    return kb.as_markup()


# ---------------- BOT ----------------

bot = Bot(TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def start(msg: Message):
    await get_user(msg.from_user.id, msg.from_user.username)
    await msg.answer("Добро пожаловать в Пула-кликер 💰", reply_markup=menu_kb())


@dp.callback_query(F.data == "menu")
async def menu(call: CallbackQuery):
    await call.message.edit_text("Главное меню:", reply_markup=menu_kb())


# ---------------- CLICK ----------------

@dp.callback_query(F.data == "click")
async def click(call: CallbackQuery):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT pula, porkule, placinde, clicks FROM users WHERE user_id=?",
                               (call.from_user.id,))
        row = await cur.fetchone()

        pula, porkule, placinde, clicks = row

        add = income(porkule, placinde)

        pula += add
        clicks += 1

        await db.execute("""
        UPDATE users SET pula=?, clicks=?
        WHERE user_id=?
        """, (pula, clicks, call.from_user.id))
        await db.commit()

    await call.answer(f"+{add} Пула 🪙", show_alert=False)


# ---------------- SHOP ----------------

@dp.callback_query(F.data == "shop")
async def shop(call: CallbackQuery):
    await call.message.edit_text("Магазин:", reply_markup=shop_kb())


@dp.callback_query(F.data == "buy_porkule")
async def buy_porkule(call: CallbackQuery):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT pula, porkule FROM users WHERE user_id=?",
                               (call.from_user.id,))
        pula, porkule = await cur.fetchone()

        if porkule >= 5:
            return await call.answer("Максимум 5 🐷", show_alert=True)

        if pula < 100:
            return await call.answer("Не хватает Пула", show_alert=True)

        await db.execute("""
        UPDATE users SET pula=?, porkule=?
        WHERE user_id=?
        """, (pula - 100, porkule + 1, call.from_user.id))
        await db.commit()

    await call.answer("Куплено 🐷")


@dp.callback_query(F.data == "buy_placinde")
async def buy_placinde(call: CallbackQuery):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT pula, placinde FROM users WHERE user_id=?",
                               (call.from_user.id,))
        pula, placinde = await cur.fetchone()

        if placinde >= 5:
            return await call.answer("Максимум 5 🥟", show_alert=True)

        if pula < 1000:
            return await call.answer("Не хватает Пула", show_alert=True)

        await db.execute("""
        UPDATE users SET pula=?, placinde=?
        WHERE user_id=?
        """, (pula - 1000, placinde + 1, call.from_user.id))
        await db.commit()

    await call.answer("Куплено 🥟")


@dp.callback_query(F.data == "buy_vip")
async def buy_vip(call: CallbackQuery):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT pula, vip FROM users WHERE user_id=?",
                               (call.from_user.id,))
        pula, vip = await cur.fetchone()

        if vip:
            return await call.answer("Уже VIP ⭐", show_alert=True)

        if pula < 25000:
            return await call.answer("Не хватает Пула", show_alert=True)

        await db.execute("""
        UPDATE users SET pula=?, vip=1
        WHERE user_id=?
        """, (pula - 25000, call.from_user.id))
        await db.commit()

    await call.answer("VIP активирован ⭐")


# ---------------- PROFILE ----------------

@dp.callback_query(F.data == "profile")
async def profile(call: CallbackQuery):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("""
        SELECT username, pula, porkule, placinde, clicks, vip
        FROM users WHERE user_id=?
        """, (call.from_user.id,))
        username, pula, porkule, placinde, clicks, vip = await cur.fetchone()

    status = "Вафло ⭐" if vip else "Вафло"

    text = f"""
👤 {username} | {status}

🪙 Пула: {pula}

🐷 Поркуле: {porkule}/5
🥟 Плэчиндэ: {placinde}/5

📈 Всего кликов: {clicks}
"""

    await call.message.edit_text(text, reply_markup=menu_kb())


# ---------------- RUN ----------------

async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
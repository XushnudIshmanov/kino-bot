from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.enums import ParseMode
import aiosqlite

from ..db import upsert_user, get_movie_by_code, search_movies_by_title, inc_views_and_log
from ..keyboards import main_menu_kb, subscribe_kb, movie_quality_kb, search_results_kb
from ..utils import is_subscribed, is_code
from ..config import DB_PATH

router = Router()


async def render_movie_page(target, code: str):
    row = await get_movie_by_code(code)
    if not row:
        if isinstance(target, CallbackQuery):
            await target.message.answer(f"❌ Bunday kod mavjud emas: {code}")
        else:
            await target.answer(f"❌ Bunday kod mavjud emas: {code}")
        return

    # poster_file_id qo‘shildi
    (code, title, year, genre, imdb, descr, poster_file_id, channel_id,
     msg_360, msg_480, msg_720, msg_1080, views, created_at) = row

    text = (
        f"🎬 <b>{title}</b>\n"
        f"🏷 Kod: <code>{code}</code>\n"
        f"📅 Yil: {year or '—'}\n"
        f"🎭 Janr: {genre or '—'}\n"
        f"⭐ IMDb: {imdb if imdb is not None else '—'}\n\n"
        f"📝 {descr or ''}"
    )

    if isinstance(target, CallbackQuery):
        await target.message.answer(text, parse_mode=ParseMode.HTML, reply_markup=movie_quality_kb(code))
    else:
        await target.answer(text, parse_mode=ParseMode.HTML, reply_markup=movie_quality_kb(code))


@router.message(Command("start"))
async def start(message: Message, bot: Bot):
    await upsert_user(message.from_user.id, message.from_user.username, message.from_user.first_name)

    if not await is_subscribed(bot, message.from_user.id):
        await message.answer(
            "❗ Botdan foydalanish uchun avval kanal(lar)ga obuna bo‘ling.\n"
            "Obuna bo‘lgach ✅ Tekshirish ni bosing.",
            reply_markup=subscribe_kb()
        )
        return

    # ✅ Deep link: /start ad123 bo‘lsa — darrov kino chiqaradi
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2:
        code = parts[1].strip()
        if is_code(code):
            await render_movie_page(message, code)
            return

    await message.answer(
        "✅ Xush kelibsiz!\nKino kodi (A123) yoki kino nomini yozing.",
        reply_markup=main_menu_kb()
    )


@router.callback_query(F.data == "check_sub")
async def check_sub(call: CallbackQuery, bot: Bot):
    if await is_subscribed(bot, call.from_user.id):
        await call.message.edit_text("✅ Obuna tasdiqlandi!\nKino kodi yoki nomini yozing.")
        await call.message.answer("Menyu:", reply_markup=main_menu_kb())
    else:
        await call.answer("Hali obuna bo‘lmadingiz.", show_alert=True)


@router.callback_query(F.data.startswith("open|"))
async def open_movie(call: CallbackQuery):
    code = call.data.split("|", 1)[1]
    await render_movie_page(call, code)
    await call.answer()


@router.callback_query(F.data.startswith("q|"))
async def send_quality(call: CallbackQuery, bot: Bot):
    _, code, q = call.data.split("|", 2)
    row = await get_movie_by_code(code)
    if not row:
        await call.answer("Bunday kod yo‘q.", show_alert=True)
        return

    (code, title, year, genre, imdb, descr, poster_file_id, channel_id,
     msg_360, msg_480, msg_720, msg_1080, views, created_at) = row

    msg_id = {"360": msg_360, "480": msg_480, "720": msg_720, "1080": msg_1080}.get(q)

    if not msg_id:
        await call.answer(f"{q}p hozircha mavjud emas.", show_alert=True)
        return

    # ✅ info xabarni o‘chirish — chatda faqat video qolsin
    try:
        await call.message.delete()
    except Exception:
        pass

    try:
        await bot.copy_message(chat_id=call.from_user.id, from_chat_id=channel_id, message_id=msg_id)
        await inc_views_and_log(call.from_user.id, code, f"{q}p")
        await call.answer("✅ Yuborildi")
    except Exception:
        await call.answer("❌ Yuborib bo‘lmadi. Bot kanalga admin qilinganmi?", show_alert=True)


@router.message(F.text)
async def text_handler(message: Message, bot: Bot):
    await upsert_user(message.from_user.id, message.from_user.username, message.from_user.first_name)

    # ✅ /add, /del, /stats ... komandalarini bu handler yutib yubormasin
    if message.text and message.text.startswith("/"):
        return

    if not await is_subscribed(bot, message.from_user.id):
        await message.answer(
            "❗ Avval kanal(lar)ga obuna bo‘ling.\nObuna bo‘lgach ✅ Tekshirish ni bosing.",
            reply_markup=subscribe_kb()
        )
        return

    text = message.text.strip()

    if text in ("🔍 Qidirish", "Qidirish"):
        await message.answer("Kino kodi (A123) yoki kino nomini yozing:")
        return

    if text == "🔥 Top kinolar":
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("SELECT code, title, year FROM movies ORDER BY views DESC LIMIT 10")
            rows = await cur.fetchall()
        if not rows:
            await message.answer("Hali kino yo‘q.")
        else:
            await message.answer("🔥 Top kinolar:", reply_markup=search_results_kb(rows))
        return

    if text == "🆕 Yangi kinolar":
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("SELECT code, title, year FROM movies ORDER BY created_at DESC LIMIT 10")
            rows = await cur.fetchall()
        if not rows:
            await message.answer("Hali kino yo‘q.")
        else:
            await message.answer("🆕 Yangi kinolar:", reply_markup=search_results_kb(rows))
        return

    # CODE search
    if is_code(text):
        row = await get_movie_by_code(text)
        if not row:
            await message.answer(f"❌ Bunday kod mavjud emas: <b>{text}</b>", parse_mode=ParseMode.HTML)
            return
        await render_movie_page(message, text)
        return

    # title search
    rows = await search_movies_by_title(text, limit=10)
    if not rows:
        await message.answer("Hech narsa topilmadi. Kod yoki boshqa nom bilan urinib ko‘ring.")
        return

    await message.answer("Natijalar:", reply_markup=search_results_kb(rows))


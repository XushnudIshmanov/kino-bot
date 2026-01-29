from aiogram import Router, F, Bot
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.dispatcher.event.bases import SkipHandler
from ..config import STORAGE_CHANNELS

from ..utils import is_admin, extract_forward_info, is_code
from ..db import save_movie, delete_movie, stats, get_all_user_ids
from ..config import FORCE_CHANNELS

router = Router()

ADD_SESSIONS = {}


@router.message(Command("add"))
async def cmd_add(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Siz admin emassiz.")
        return
    ADD_SESSIONS[message.from_user.id] = {"step": "code", "data": {}}
    await message.answer("✅ Kino qo‘shish boshlandi.\n\n1) Kino KOD kiriting (masalan: ad123):")


@router.message(Command("del"))
async def cmd_del(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Siz admin emassiz.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Kodni yozing: /del ad123")
        return
    code = parts[1].strip()
    ok = await delete_movie(code)
    await message.answer("✅ O‘chirildi" if ok else "❌ Topilmadi")


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Siz admin emassiz.")
        return
    users_count, top = await stats()
    text = f"👥 Users: {users_count}\n\n🔥 Top 10:\n"
    for code, title, views in top:
        text += f"• {code} — {title} ({views})\n"
    await message.answer(text)


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, bot: Bot):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Siz admin emassiz.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Matn yozing: /broadcast Salom hammaga!")
        return

    text = parts[1]
    user_ids = await get_all_user_ids()
    sent = 0
    for uid in user_ids:
        try:
            await bot.send_message(uid, text)
            sent += 1
        except Exception:
            pass
    await message.answer(f"✅ Yuborildi: {sent}/{len(user_ids)}")


@router.message(F.text)
async def add_flow_text(message: Message, bot: Bot):
    uid = message.from_user.id
    if uid not in ADD_SESSIONS or not is_admin(uid):
        raise SkipHandler

    sess = ADD_SESSIONS[uid]
    step = sess["step"]
    text = (message.text or "").strip()

    if text.startswith("/"):
         raise SkipHandler

    if step == "code":
        if not is_code(text):
            await message.answer("❌ Kod noto‘g‘ri. Masalan: ad123 yoki AB12\nQayta kiriting:")
            return
        sess["data"]["code"] = text
        sess["step"] = "title"
        await message.answer("2) Kino nomini yozing:")
        return

    if step == "title":
        sess["data"]["title"] = text
        sess["step"] = "year"
        await message.answer("3) Yilni yozing (masalan 2024) yoki 0:")
        return

    if step == "year":
        try:
            year = int(text)
        except ValueError:
            await message.answer("❌ Yil faqat raqam. Qayta yozing:")
            return
        sess["data"]["year"] = year if year != 0 else None
        sess["step"] = "genre"
        await message.answer("4) Janrni yozing (masalan: Action, Comedy):")
        return

    if step == "genre":
        sess["data"]["genre"] = text
        sess["step"] = "imdb"
        await message.answer("5) IMDb reyting (masalan 7.8) yoki 0:")
        return

    if step == "imdb":
        try:
            imdb = float(text)
        except ValueError:
            await message.answer("❌ IMDb raqam bo‘lsin (7.8). Qayta yozing:")
            return
        sess["data"]["imdb"] = None if imdb == 0 else imdb
        sess["step"] = "descr"
        await message.answer("6) Qisqacha tavsif yozing (xohlasangiz bo‘sh ham bo‘ladi):")
        return

    if step == "descr":
        sess["data"]["descr"] = text
        sess["step"] = "poster"
        await message.answer("7) Endi kino POSTER rasmini yuboring (photo).")
        return

    # Bu bosqichlarda text faqat "yoq"
    if step in ("360", "480", "720", "1080"):
        if text.lower() != "yoq":
            await message.answer("❗ Iltimos kanaldagi postni FORWARD qiling yoki 'yoq' deb yozing.")
            return

        next_step = {"360": "480", "480": "720", "720": "1080", "1080": "done"}[step]
        sess["step"] = next_step

        if next_step == "480":
            await message.answer("480p postni FORWARD qiling (yo‘q bo‘lsa: yoq)")
        elif next_step == "720":
            await message.answer("720p postni FORWARD qiling (yo‘q bo‘lsa: yoq)")
        elif next_step == "1080":
            await message.answer("1080p postni FORWARD qiling (yo‘q bo‘lsa: yoq)")
        else:
            await finalize_add(uid, message, bot)
        return


@router.message(F.photo)
async def add_flow_poster(message: Message):
    uid = message.from_user.id
    if uid not in ADD_SESSIONS or not is_admin(uid):
        raise SkipHandler

    sess = ADD_SESSIONS[uid]
    if sess["step"] != "poster":
        raise SkipHandler

    # eng yaxshi sifatdagi rasm file_id
    poster_file_id = message.photo[-1].file_id
    sess["data"]["poster_file_id"] = poster_file_id

    sess["step"] = "360"
    await message.answer("✅ Poster saqlandi.\n8) Endi kanaldagi 360p postni botga FORWARD qiling.\nAgar yo‘q bo‘lsa: yoq deb yozing.")


@router.message(F.forward_from_chat | F.forward_from_message_id)
async def add_flow_forward(message: Message, bot: Bot):
    uid = message.from_user.id
    if uid not in ADD_SESSIONS or not is_admin(uid):
        raise SkipHandler

    sess = ADD_SESSIONS[uid]
    step = sess["step"]
    if step not in ("360", "480", "720", "1080"):
        raise SkipHandler

    info = extract_forward_info(message)
    if not info:
        await message.answer("❌ Bu forward kanal postidan emas. Kanal postini forward qiling.")
        return

    channel_id, msg_id = info

    if STORAGE_CHANNELS and channel_id not in STORAGE_CHANNELS:
        await message.answer("❌ Video faqat storage kanaldan bo‘lishi kerak.")
        return


    sess["data"]["channel_id"] = channel_id

    if step == "360":
        sess["data"]["msg_360"] = msg_id
        sess["step"] = "480"
        await message.answer("✅ 360p saqlandi.\nEndi 480p postni forward qiling (yo‘q bo‘lsa: yoq)")
    elif step == "480":
        sess["data"]["msg_480"] = msg_id
        sess["step"] = "720"
        await message.answer("✅ 480p saqlandi.\nEndi 720p postni forward qiling (yo‘q bo‘lsa: yoq)")
    elif step == "720":
        sess["data"]["msg_720"] = msg_id
        sess["step"] = "1080"
        await message.answer("✅ 720p saqlandi.\nEndi 1080p postni forward qiling (yo‘q bo‘lsa: yoq)")
    elif step == "1080":
        sess["data"]["msg_1080"] = msg_id
        sess["step"] = "done"
        await finalize_add(uid, message, bot)


async def finalize_add(uid: int, message: Message, bot: Bot):
    sess = ADD_SESSIONS.get(uid)
    if not sess:
        return

    data = sess["data"]

    data.setdefault("msg_360", None)
    data.setdefault("msg_480", None)
    data.setdefault("msg_720", None)
    data.setdefault("msg_1080", None)

    if "channel_id" not in data:
        await message.answer("❌ Kanal postini forward qilmagansiz. Qayta /add qiling.")
        ADD_SESSIONS.pop(uid, None)
        return

    if "poster_file_id" not in data:
        await message.answer("❌ Poster yuborilmadi. Qayta /add qiling.")
        ADD_SESSIONS.pop(uid, None)
        return

    await save_movie(data)

    # ✅ Kanalga rasm + info + "Tomosha qilish" tugmasi
    me = await bot.get_me()
    bot_username = me.username
    watch_url = f"https://t.me/{bot_username}?start={data['code']}"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Tomosha qilish", url=watch_url)]
    ])

    caption = (
        f"🎬 <b>{data['title']}</b>\n"
        f"🏷 Kod: <code>{data['code']}</code>\n"
        f"📅 Yil: {data.get('year') or '—'}\n"
        f"🎭 Janr: {data.get('genre') or '—'}\n"
        f"⭐ IMDb: {data.get('imdb') if data.get('imdb') is not None else '—'}\n\n"
        f"📝 {data.get('descr') or ''}"
    )

    try:
        await bot.send_photo(
            chat_id=data["channel_id"],
            photo=data["poster_file_id"],
            caption=caption,
            parse_mode=ParseMode.HTML,
            reply_markup=kb
        )
    except Exception:
        # Agar kanalga rasm yuborishda muammo bo‘lsa ham, kino dbda saqlangan bo‘ladi
        pass

    await message.answer(
        f"✅ Kino qo‘shildi!\n\n"
        f"🎬 <b>{data['title']}</b>\n"
        f"🏷 Kod: <code>{data['code']}</code>\n"
        f"📢 Kanal postiga ham 🎬 Tomosha qilish tugmasi bilan joylandi.",
        parse_mode=ParseMode.HTML
    )

    ADD_SESSIONS.pop(uid, None)


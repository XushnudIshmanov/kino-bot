from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)

from .config import FORCE_CHANNEL_LINKS


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Qidirish"), KeyboardButton(text="🔥 Top kinolar")],
            [KeyboardButton(text="🆕 Yangi kinolar")],
        ],
        resize_keyboard=True
    )


def subscribe_kb() -> InlineKeyboardMarkup:
    buttons = []

    # Kanal(lar) tugmasi
    for item in FORCE_CHANNEL_LINKS:
        s = item.strip()

        # Agar full link bo'lsa (https://t.me/...)
        if s.startswith("http://") or s.startswith("https://"):
            url = s
            title = "📢 Kanal"
        else:
            # username bo'lsa: kinochi_bot2 yoki @kinochi_bot2
            username = s.replace("@", "")
            url = f"https://t.me/{username}"
            title = f"📢 {username}"

        buttons.append([InlineKeyboardButton(text=title, url=url)])

    # Tekshirish tugmasi
    buttons.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def movie_quality_kb(code: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎞 360p", callback_data=f"q|{code}|360"),
            InlineKeyboardButton(text="🎞 480p", callback_data=f"q|{code}|480"),
        ],
        [
            InlineKeyboardButton(text="🎞 720p", callback_data=f"q|{code}|720"),
            InlineKeyboardButton(text="🎞 1080p", callback_data=f"q|{code}|1080"),
        ],
    ])


def search_results_kb(rows) -> InlineKeyboardMarkup:
    ik = []
    for code, title, year in rows:
        label = f"{title} ({year})" if year else title
        ik.append([InlineKeyboardButton(text=label, callback_data=f"open|{code}")])
    return InlineKeyboardMarkup(inline_keyboard=ik)



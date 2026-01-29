import re
from aiogram import Bot
from aiogram.types import Message

from .config import FORCE_CHANNELS, ADMINS

CODE_RE = re.compile(r"^[A-Za-z0-9_-]{2,20}$")


def is_admin(user_id: int) -> bool:
    return user_id in ADMINS


def is_code(text: str) -> bool:
    return bool(CODE_RE.match((text or "").strip()))


def extract_forward_info(message: Message):
    """
    Kanal postidan forward qilinganda:
    - channel_id (forward qilingan kanal)
    - msg_id (kanaldagi original post id)
    ni qaytaradi.

    Aiogram v3 da ko'pincha forward_origin ishlatiladi.
    """
    # 1) Yangi usul (aiogram v3): forward_origin
    try:
        origin = getattr(message, "forward_origin", None)
        if origin and getattr(origin, "type", None) == "channel":
            chat = getattr(origin, "chat", None)
            msg_id = getattr(origin, "message_id", None)
            if chat and msg_id:
                return int(chat.id), int(msg_id)
    except Exception:
        pass

    # 2) Eski usul: forward_from_chat + forward_from_message_id
    fchat = getattr(message, "forward_from_chat", None)
    fmid = getattr(message, "forward_from_message_id", None)
    if fchat and fmid:
        return int(fchat.id), int(fmid)

    return None


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    """
    FORCE_CHANNELS bo'sh bo'lsa -> True.
    Aks holda user har bir kanalda member bo'lishi kerak.
    """
    if not FORCE_CHANNELS:
        return True

    for ch in FORCE_CHANNELS:
        try:
            member = await bot.get_chat_member(chat_id=ch, user_id=user_id)
            if member.status in ("left", "kicked"):
                return False
        except Exception:
            # kanal topilmasa yoki botga ruxsat bo'lmasa -> obuna yo'q deb hisoblaymiz
            return False

    return True

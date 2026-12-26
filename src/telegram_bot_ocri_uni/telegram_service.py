import re
from html import escape

import telegram
from telegram.constants import ParseMode
from telegram.error import BadRequest

# Blogger feed thumbnails are 72px crops, e.g. ".../s72-w795-h631-c/img.jpg" or "...=s72-w666-h529-c".
# Swapping that size segment for "s1200" returns the full image (up to 1200px).
_BLOGGER_SIZE = re.compile(r"([/=])s72(-[^/]*)?(?=/|$)")


def full_size_image(thumbnail: str | None) -> str | None:
    if not thumbnail:
        return None
    return _BLOGGER_SIZE.sub(r"\1s1200", thumbnail, count=1)


def format_message(publication: dict) -> str:
    title = escape(publication["title"] or "Nueva publicación")
    url = escape(publication["url"] or "", quote=True)
    return f'<b>{title}</b>\n\n<a href="{url}">Ver publicación</a>'


async def send_message(bot_token: str, chat_id: str, publication: dict) -> None:
    text = format_message(publication)
    photo = full_size_image(publication.get("thumbnail"))
    bot = telegram.Bot(token=bot_token)
    async with bot:
        if photo:
            try:
                await bot.send_photo(
                    chat_id=chat_id,
                    photo=photo,
                    caption=text,
                    parse_mode=ParseMode.HTML,
                )
                return
            except BadRequest:
                # Telegram could not fetch or accept the image; fall back to plain text.
                pass
        await bot.send_message(chat_id=chat_id, text=text, parse_mode=ParseMode.HTML)

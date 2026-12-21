from html import escape

import telegram
from telegram.constants import ParseMode


def format_message(publication: dict) -> str:
    title = escape(publication["title"] or "Nueva publicación")
    url = escape(publication["url"] or "", quote=True)
    return f'<b>{title}</b>\n\n<a href="{url}">Ver publicación</a>'


async def send_message(bot_token: str, chat_id: str, publication: dict) -> None:
    bot = telegram.Bot(token=bot_token)
    async with bot:
        await bot.send_message(
            chat_id=chat_id,
            text=format_message(publication),
            parse_mode=ParseMode.HTML,
        )

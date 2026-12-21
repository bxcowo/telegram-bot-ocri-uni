import telegram


async def send_message(bot_token, chat_id, publication):
    bot = telegram.Bot(token=bot_token)
    async with bot:
        print(await bot.get_me())

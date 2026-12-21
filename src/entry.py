from json.decoder import JSONDecodeError

from workers import Response, WorkerEntrypoint

from telegram_bot_ocri_uni import (
    add_publication,
    find_publications,
    get_feed,
    parse,
    send_message,
)


class Default(WorkerEntrypoint):
    async def fetch(self):
        try:
            feed = await get_feed()
            parsed_feed = parse(feed)
            for publication in parsed_feed:
                db_publication = await find_publications(
                    self.env.ocri_uni_db, publication["id"]
                )
                if not db_publication:
                    await add_publication(self.env.ocri_uni_db, publication)
                    await send_message(self.env.telegram_bot_token, publication)
            return Response(200)
        except JSONDecodeError as e:
            return Response(str(e), status=500)

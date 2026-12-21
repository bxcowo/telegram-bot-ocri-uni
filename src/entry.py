from datetime import UTC, datetime
from xml.etree.ElementTree import ParseError

from workers import Response, WorkerEntrypoint

from telegram_bot_ocri_uni import (
    add_publication,
    find_publications,
    get_feed,
    parse,
    send_message,
)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        try:
            feed = await get_feed()
            parsed_feed = parse(feed)
        except (RuntimeError, ParseError) as e:
            return Response(str(e), status=502)

        for publication in parsed_feed:
            db_publication = await find_publications(
                self.env.ocri_uni_db, publication["id"]
            )
            if db_publication:
                continue
            await send_message(
                self.env.TELEGRAM_BOT_TOKEN,
                self.env.TELEGRAM_CHANNEL_ID,
                publication,
            )
            publication["notified_at"] = datetime.now(UTC).isoformat()
            await add_publication(self.env.ocri_uni_db, publication)

        return Response("OK")

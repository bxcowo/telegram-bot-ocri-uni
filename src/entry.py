import asyncio
from datetime import UTC, datetime
from xml.etree.ElementTree import ParseError

import telegram
from workers import Response, WorkerEntrypoint

from telegram_bot_ocri_uni import (
    add_publication,
    find_publications,
    get_feed,
    parse,
    send_message,
)

# Workers (free plan) allow 50 subrequests per invocation: 1 feed fetch + 1 getMe
# + up to 2 per publication (photo, text fallback). Anything above this waits for the next run.
MAX_SENDS_PER_RUN = 20
# Telegram allows ~20 messages/minute per channel; space out bursts.
SEND_INTERVAL_SECONDS = 3.5


class Default(WorkerEntrypoint):
    async def notify_new_publications(self) -> int:
        db = self.env.ocri_uni_db
        feed = await get_feed()
        # The feed lists newest first; notify oldest first so the channel stays in order.
        pending = [
            p for p in reversed(parse(feed)) if not await find_publications(db, p["id"])
        ][:MAX_SENDS_PER_RUN]
        if not pending:
            return 0

        # DRY_RUN=1 records publications without messaging the channel (tests, seeding).
        if str(getattr(self.env, "DRY_RUN", "") or "") == "1":
            for publication in pending:
                await self._record(db, publication)
            return len(pending)

        sent = 0
        async with telegram.Bot(token=self.env.TELEGRAM_BOT_TOKEN) as bot:
            for publication in pending:
                if sent:
                    await asyncio.sleep(SEND_INTERVAL_SECONDS)
                await send_message(bot, self.env.TELEGRAM_CHANNEL_ID, publication)
                await self._record(db, publication)
                sent += 1
        return sent

    @staticmethod
    async def _record(db, publication):
        publication["notified_at"] = datetime.now(UTC).isoformat()
        await add_publication(db, publication)

    async def fetch(self, request):
        try:
            sent = await self.notify_new_publications()
        except (RuntimeError, ParseError) as e:
            return Response(str(e), status=502)
        return Response(f"OK: {sent} sent")

    async def scheduled(self, controller, *args):
        sent = await self.notify_new_publications()
        print(f"scheduled run: {sent} sent")

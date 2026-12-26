import asyncio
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
    async def notify_new_publications(self) -> int:
        feed = await get_feed()
        # DRY_RUN=1 records publications without messaging the channel (tests, seeding).
        dry_run = str(getattr(self.env, "DRY_RUN", "") or "") == "1"
        sent = 0
        # The feed lists newest first; notify oldest first so the channel stays in order.
        for publication in reversed(parse(feed)):
            if await find_publications(self.env.ocri_uni_db, publication["id"]):
                continue
            if not dry_run:
                if sent:
                    # Telegram allows ~20 messages/minute per channel; space out bursts.
                    await asyncio.sleep(3.5)
                await send_message(
                    self.env.TELEGRAM_BOT_TOKEN,
                    self.env.TELEGRAM_CHANNEL_ID,
                    publication,
                )
            publication["notified_at"] = datetime.now(UTC).isoformat()
            await add_publication(self.env.ocri_uni_db, publication)
            sent += 1
        return sent

    async def fetch(self, request):
        try:
            sent = await self.notify_new_publications()
        except (RuntimeError, ParseError) as e:
            return Response(str(e), status=502)
        return Response(f"OK: {sent} sent")

    async def scheduled(self, controller, *args):
        sent = await self.notify_new_publications()
        print(f"scheduled run: {sent} sent")

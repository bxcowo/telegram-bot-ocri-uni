"""Generate SQL that marks the current feed as already notified, without sending messages.

Usage:
    python scripts/seed_sql.py [--skip-latest N] > seed.sql
    npx wrangler d1 execute ocri-uni-db --local --file=seed.sql    # or --remote

--skip-latest N leaves the N newest publications out, so the next run sends only those.
"""

import argparse
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "telegram_bot_ocri_uni"))
from xml_parser import parse  # noqa: E402

FEED_URL = "https://cooperacion-uni.blogspot.com/feeds/posts/default"


def sql_str(value: str | None) -> str:
    return "NULL" if value is None else "'" + value.replace("'", "''") + "'"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-latest", type=int, default=0)
    args = parser.parse_args()

    with urllib.request.urlopen(FEED_URL, timeout=30) as response:
        publications = parse(response.read().decode("utf-8"))

    seeded_at = datetime.now(UTC).isoformat()
    for publication in publications[args.skip_latest :]:
        values = ", ".join(
            sql_str(v)
            for v in (
                publication["id"],
                publication["title"],
                publication["url"],
                publication["published_at"],
                seeded_at,
            )
        )
        print(
            "INSERT OR IGNORE INTO publications "
            f"(id, title, url, published_at, notified_at) VALUES ({values});"
        )


if __name__ == "__main__":
    main()

from workers import fetch

FEED_URL = "https://cooperacion-uni.blogspot.com/feeds/posts/default"


async def get_feed() -> str:
    response = await fetch(FEED_URL)
    if not response.ok:
        raise RuntimeError(f"HTTP error: {response.status}")
    return await response.text()

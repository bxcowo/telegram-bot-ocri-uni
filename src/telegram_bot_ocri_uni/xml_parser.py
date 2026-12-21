import xml.etree.ElementTree as ET

NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "media": "http://search.yahoo.com/mrss/",
}


def parse(body: str) -> list[dict]:
    root = ET.fromstring(body)
    publications = []

    for entry in root.findall("atom:entry", NAMESPACES):
        link = entry.find("atom:link[@rel='alternate']", NAMESPACES)
        thumbnail = entry.find("atom:media:thumbnail", NAMESPACES)
        publications.append(
            {
                "id": entry.findtext("atom:id", namespaces=NAMESPACES),
                "title": entry.findtext("atom:title", namespaces=NAMESPACES),
                "published_at": entry.findtext("atom:published", namespaces=NAMESPACES),
                "thumbnail": thumbnail.get("url") if thumbnail is not None else None,
                "url": link.get("href") if link is not None else None,
            }
        )

    return publications

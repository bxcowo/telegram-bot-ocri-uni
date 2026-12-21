async def find_publications(db, publication_id):
    query = "SELECT * FROM publications WHERE id = ?"
    return await db.prepare(query).bind(publication_id).first()


async def add_publication(db, publication):
    query = "INSERT INTO publications (id, title, url, published_at, notified_at) VALUES (?, ?, ?, ?, ?)"
    await (
        db.prepare(query)
        .bind(
            publication["id"],
            publication["title"],
            publication["url"],
            publication["published_at"],
            publication["notified_at"],
        )
        .execute()
    )

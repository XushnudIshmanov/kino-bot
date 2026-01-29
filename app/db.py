from datetime import datetime
import aiosqlite
from .config import DB_PATH


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            joined_at TEXT
        )
        """)

        # movies table (poster_file_id qo‘shildi)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            code TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            year INTEGER,
            genre TEXT,
            imdb REAL,
            descr TEXT,
            poster_file_id TEXT,
            channel_id INTEGER NOT NULL,
            msg_360 INTEGER,
            msg_480 INTEGER,
            msg_720 INTEGER,
            msg_1080 INTEGER,
            views INTEGER DEFAULT 0,
            created_at TEXT
        )
        """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS watch_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            code TEXT,
            quality TEXT,
            watched_at TEXT
        )
        """)
        await db.commit()

    # migration: eski db bo‘lsa poster_file_id yo‘q bo‘lishi mumkin
    await _migrate_add_poster_column()


async def _migrate_add_poster_column() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("PRAGMA table_info(movies)")
        cols = [row[1] for row in await cur.fetchall()]
        if "poster_file_id" not in cols:
            await db.execute("ALTER TABLE movies ADD COLUMN poster_file_id TEXT")
            await db.commit()


async def upsert_user(user_id: int, username: str = "", first_name: str = "") -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT OR IGNORE INTO users(user_id, username, first_name, joined_at)
        VALUES(?, ?, ?, ?)
        """, (user_id, username or None, first_name or None, datetime.utcnow().isoformat()))
        await db.commit()


async def get_movie_by_code(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("""
        SELECT
            code, title, year, genre, imdb, descr, poster_file_id, channel_id,
            msg_360, msg_480, msg_720, msg_1080, views, created_at
        FROM movies
        WHERE code = ?
        """, (code,))
        return await cur.fetchone()



async def search_movies_by_title(q: str, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("""
        SELECT code, title, year FROM movies
        WHERE lower(title) LIKE ?
        ORDER BY views DESC
        LIMIT ?
        """, (f"%{q.lower()}%", limit))
        return await cur.fetchall()


async def save_movie(data: dict) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT INTO movies(code, title, year, genre, imdb, descr, poster_file_id, channel_id,
                           msg_360, msg_480, msg_720, msg_1080, views, created_at)
        VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
        """, (
            data["code"], data["title"], data.get("year"), data.get("genre"),
            data.get("imdb"), data.get("descr"), data.get("poster_file_id"),
            data["channel_id"],
            data.get("msg_360"), data.get("msg_480"), data.get("msg_720"), data.get("msg_1080"),
            datetime.utcnow().isoformat()
        ))
        await db.commit()


async def delete_movie(code: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("DELETE FROM movies WHERE code = ?", (code,))
        await db.commit()
        return cur.rowcount > 0


async def inc_views_and_log(user_id: int, code: str, quality: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE movies SET views = views + 1 WHERE code = ?", (code,))
        await db.execute("""
        INSERT INTO watch_logs(user_id, code, quality, watched_at)
        VALUES(?, ?, ?, ?)
        """, (user_id, code, quality, datetime.utcnow().isoformat()))
        await db.commit()


async def stats():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        users_count = (await cur.fetchone())[0]

        cur = await db.execute("""
            SELECT code, title, views FROM movies
            ORDER BY views DESC
            LIMIT 10
        """)
        top = await cur.fetchall()
        return users_count, top


async def get_all_user_ids():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users")
        rows = await cur.fetchall()
        return [r[0] for r in rows]


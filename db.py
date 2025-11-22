# db.py
import aiosqlite
import time

DB_PATH = "posted.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS posted (
            reddit_id TEXT PRIMARY KEY,
            subreddit TEXT,
            title TEXT,
            url TEXT,
            timestamp INTEGER
        )
        """)
        await db.commit()

async def has_posted(reddit_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT 1 FROM posted WHERE reddit_id = ?", (reddit_id,))
        row = await cursor.fetchone()
        return row is not None

async def mark_posted(reddit_id: str, subreddit: str, title: str, url: str):
    ts = int(time.time())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO posted (reddit_id, subreddit, title, url, timestamp) VALUES (?, ?, ?, ?, ?)",
            (reddit_id, subreddit, title, url, ts)
        )
        await db.commit()

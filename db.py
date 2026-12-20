import psycopg
from config import DATABASE_URL

def get_conn():
    return psycopg.connect(DATABASE_URL)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS channels (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    username TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS apps (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT,
                    username TEXT,
                    channel_id INTEGER,
                    channel_name TEXT,
                    name TEXT,
                    age TEXT,
                    experience TEXT,
                    link TEXT,
                    time TEXT,
                    reason TEXT,
                    source TEXT DEFAULT 'form',
                    status TEXT DEFAULT 'pending',
                    created_at TEXT
                )
            """)
            conn.commit()

def seed_channels(channels_raw: str):
    if not channels_raw:
        return
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM channels")
            if cur.fetchone()[0] > 0:
                return
            for item in channels_raw.split(","):
                item = item.strip()
                if not item:
                    continue
                if ":" in item:
                    name, username = item.split(":", 1)
                else:
                    name, username = item, ""
                cur.execute(
                    "INSERT INTO channels (name, username) VALUES (%s, %s)",
                    (name.strip(), username.strip())
                )
            conn.commit()

def get_channels():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name FROM channels ORDER BY id")
            return cur.fetchall()

def get_channel(channel_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT name FROM channels WHERE id=%s", (channel_id,))
            return cur.fetchone()

def insert_app(user_id, username, channel_id, channel_name,
               name, age, experience, link, time, reason, source, created_at):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO apps (user_id, username, channel_id, channel_name,
                                  name, age, experience, link, time, reason, source, created_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id
            """, (user_id, username, channel_id, channel_name,
                  name, age, experience, link, time, reason, source, created_at))
            app_id = cur.fetchone()[0]
            conn.commit()
            return app_id

def get_recent_apps(limit=20):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, username, channel_name, source, status
                FROM apps ORDER BY id DESC LIMIT %s
            """, (limit,))
            return cur.fetchall()

def get_apps_by_channel(channel_id: int, limit=30):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, username, source, status
                FROM apps WHERE channel_id=%s ORDER BY id DESC LIMIT %s
            """, (channel_id, limit))
            return cur.fetchall()

def get_stats():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status, COUNT(*) FROM apps GROUP BY status")
            by_status = dict(cur.fetchall())
            cur.execute("""
                SELECT c.name, COUNT(a.id)
                FROM channels c LEFT JOIN apps a ON a.channel_id = c.id
                GROUP BY c.id ORDER BY c.id
            """)
            by_channel = cur.fetchall()
            return by_status, by_channel

def update_status(app_id: int, status: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE apps SET status=%s WHERE id=%s", (status, app_id))
            conn.commit()

def get_app_owner(app_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, channel_name FROM apps WHERE id=%s", (app_id,))
            return cur.fetchone()

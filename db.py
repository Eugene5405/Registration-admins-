import psycopg
from config import DATABASE_URL

def get_conn():
    return psycopg.connect(DATABASE_URL)

# ==================== ИНИЦИАЛИЗАЦИЯ ====================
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
                    source TEXT DEFAULT 'form',
                    status TEXT DEFAULT 'pending',
                    created_at TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS questions (
                    id SERIAL PRIMARY KEY,
                    text TEXT NOT NULL,
                    position INTEGER NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS answers (
                    id SERIAL PRIMARY KEY,
                    app_id INTEGER REFERENCES apps(id) ON DELETE CASCADE,
                    question_text TEXT,
                    answer TEXT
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

def seed_default_questions():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM questions")
            if cur.fetchone()[0] > 0:
                return
            defaults = [
                "Как вас зовут?",
                "Сколько вам лет?",
                "Есть ли опыт администрирования? Расскажите.",
                "Ссылка на профиль/канал (если есть).",
                "Сколько времени в день готовы уделять?",
                "Почему хотите стать админом именно этого канала?",
            ]
            for i, text in enumerate(defaults, start=1):
                cur.execute(
                    "INSERT INTO questions (text, position) VALUES (%s, %s)",
                    (text, i)
                )
            conn.commit()

# ==================== КАНАЛЫ ====================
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

def add_channel(name: str, username: str = ""):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO channels (name, username) VALUES (%s, %s) RETURNING id",
                (name, username)
            )
            cid = cur.fetchone()[0]
            conn.commit()
            return cid

def delete_channel(channel_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM channels WHERE id=%s", (channel_id,))
            conn.commit()

# ==================== ВОПРОСЫ ====================
def get_questions():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, text, position FROM questions ORDER BY position, id")
            return cur.fetchall()

def add_question(text: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(position), 0) FROM questions")
            pos = cur.fetchone()[0] + 1
            cur.execute(
                "INSERT INTO questions (text, position) VALUES (%s, %s) RETURNING id",
                (text, pos)
            )
            qid = cur.fetchone()[0]
            conn.commit()
            return qid

def delete_question(qid: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM questions WHERE id=%s", (qid,))
            conn.commit()

# ==================== ЗАЯВКИ ====================
def insert_app(user_id, username, channel_id, channel_name,
               name, source, created_at):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO apps (user_id, username, channel_id, channel_name,
                                  name, source, created_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id
            """, (user_id, username, channel_id, channel_name,
                  name, source, created_at))
            app_id = cur.fetchone()[0]
            conn.commit()
            return app_id

def add_answer(app_id: int, question_text: str, answer: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO answers (app_id, question_text, answer) VALUES (%s,%s,%s)",
                (app_id, question_text, answer)
            )
            conn.commit()

def get_answers(app_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT question_text, answer FROM answers WHERE app_id=%s ORDER BY id",
                (app_id,)
            )
            return cur.fetchall()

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

import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

DB_PATH = 'users.db'

class UserDatabase:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT UNIQUE,
                first_name TEXT,
                last_name TEXT,
                registered_at TEXT,
                last_seen TEXT
            )
        ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS user_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                action TEXT,
                chat_id INTEGER,
                timestamp TEXT
            )
        ''')
        conn.commit()
        conn.close()
        logger.info("✅ База пользователей готова")

    def register_user(self, user_id: int, username: str, first_name: str, last_name: str = "") -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()
            c.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
            if c.fetchone():
                c.execute('''
                    UPDATE users SET username = ?, first_name = ?, last_name = ?, last_seen = ?
                    WHERE user_id = ?
                ''', (username, first_name, last_name, now, user_id))
            else:
                c.execute('''
                    INSERT INTO users (user_id, username, first_name, last_name, registered_at, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, username, first_name, last_name, now, now))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка рега: {e}")
            return False

    def get_user_by_username(self, username: str) -> Optional[dict]:
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute('SELECT * FROM users WHERE LOWER(username) = ?', (username.lower(),))
            row = c.fetchone()
            conn.close()
            if not row:
                return None
            return dict(row)
        except Exception as e:
            logger.error(f"❌ Ошибка поиска по нику: {e}")
            return None

    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            row = c.fetchone()
            conn.close()
            if not row:
                return None
            return dict(row)
        except Exception as e:
            logger.error(f"❌ Ошибка поиска по айди: {e}")
            return None

    def update_last_seen(self, user_id: int) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()
            c.execute('UPDATE users SET last_seen = ? WHERE user_id = ?', (now, user_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"⚠️ Ошибка апдейта тайма: {e}")
            return False

    def get_all_users(self) -> list:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute('SELECT username, user_id, first_name, registered_at FROM users ORDER BY registered_at DESC')
            rows = c.fetchall()
            conn.close()
            return rows
        except Exception as e:
            logger.error(f"❌ Ошибка списка: {e}")
            return []

    def count_actions_since(self, user_id: int, since_iso: str) -> int:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            if since_iso:
                c.execute(
                    'SELECT COUNT(*) FROM user_activity WHERE user_id = ? AND timestamp >= ?',
                    (user_id, since_iso)
                )
            else:
                c.execute(
                    'SELECT COUNT(*) FROM user_activity WHERE user_id = ?',
                    (user_id,)
                )
            row = c.fetchone()
            conn.close()
            return row[0] if row else 0
        except Exception as e:
            logger.error(f"❌ Ошибка счёта активности: {e}")
            return 0

    def log_activity(self, user_id: int, username: str, action: str, chat_id: int = None):
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()
            c.execute('''
                INSERT INTO user_activity (user_id, username, action, chat_id, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, username, action, chat_id, now))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"⚠️ Ошибка лога: {e}")


    def get_top_active_users(self, chat_id: int, period_days=None, limit=50):
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()

            if period_days is None:
                c.execute('''
                    SELECT u.username, u.first_name, COUNT(a.id) as action_count
                    FROM users u
                    LEFT JOIN user_activity a ON u.user_id = a.user_id AND a.chat_id = ?
                    WHERE a.chat_id IS NOT NULL
                    GROUP BY u.user_id
                    ORDER BY action_count DESC
                    LIMIT ?
                ''', (chat_id, limit))
            else:
                cutoff = (datetime.now() - timedelta(days=period_days)).isoformat()
                c.execute('''
                    SELECT u.username, u.first_name, COUNT(a.id) as action_count
                    FROM users u
                    LEFT JOIN user_activity a ON u.user_id = a.user_id AND a.chat_id = ? AND a.timestamp >= ?
                    WHERE a.chat_id IS NOT NULL
                    GROUP BY u.user_id
                    ORDER BY action_count DESC
                    LIMIT ?
                ''', (chat_id, cutoff, limit))

            rows = c.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"❌ Ошибка получения топа: {e}")
            return []


    def get_inactive_users(self, chat_id: int, days=7):
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()

            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            c.execute('''
                SELECT DISTINCT u.username, u.first_name, u.last_seen
                FROM users u
                INNER JOIN user_activity a ON u.user_id = a.user_id AND a.chat_id = ?
                WHERE u.last_seen < ?
                ORDER BY u.last_seen ASC
            ''', (chat_id, cutoff))

            rows = c.fetchall()
            conn.close()

            result = []
            now = datetime.now()
            for row in rows:
                try:
                    last_seen_dt = datetime.fromisoformat(row['last_seen'])
                    days_inactive = (now - last_seen_dt).days
                except Exception:
                    days_inactive = 0
                result.append({
                    'username': row['username'],
                    'first_name': row['first_name'],
                    'last_seen': row['last_seen'],
                    'days_inactive': days_inactive
                })

            return result
        except Exception as e:
            logger.error(f"❌ Ошибка получения неактивных: {e}")
            return []
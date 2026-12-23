import sqlite3
import logging
import hashlib
import random
import json
from datetime import datetime, timedelta
from typing import Optional, Tuple

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler
from telegram.constants import ParseMode

logger = logging.getLogger(__name__)


RELATIONSHIP_LEVELS = {
    1: "💕 Начало отношений",
    2: "💖 Симпатия",
    3: "💗 Привязанность",
    4: "💓 Любовь",
    5: "💞 Крепкая любовь",
    6: "💑 Пара",
    7: "💝 Вечная любовь",
    8: "💍 Помолвка",
    9: "👰 Брак"
}

MAX_ENERGY = 350
START_ENERGY = 50
ENERGY_DECAY_PER_DAY = 10


LEVEL_ENERGY_THRESHOLDS = {
    1: 60,
    2: 120,
    3: 180,
    4: 260,
    5: 340,
    6: 350,
    7: 999,
    8: 999
}

NORMAL_ACTIONS_ENERGY = {
    'обнять': 3,
    'погладить': 2,
    'поцеловать': 5,
    'лизать': 2,
    'кусь': 2,
    'пригласить на чай': 3,
    'потискать': 3,
    'уложить спать': 4,
    'лечь рядом': 4,
    'дать вкусняшку': 3,
    'дать пять': 2,
    'укрыть': 2,
    'покормить': 3,
    'облизнуть': 2,
    'подмигнуть': 2,
    'улыбнуться': 2,
    'пощекотать': 3,
    'одеть подгузник': 3,
    'шлёпнуть': 2,
    'почесать за ушком': 2,
    'стукнуть': 1,
    'связать': 3,
    'ударить': 1,
    'сделать минет': 8,
    'сделать куни': 8,
    'заняться сексом': 10,
    'пососать грудь': 5,
    'укусить': 2,
    'сильно укусить': 3,
    'поплескаться в воде': 4,
    'искупать': 4,
    'взять на ручки': 3,
    'чмокнуть в лобик': 3,
    'чмокнуть в щёчку': 3,
    'почесать животик': 2,
    'переодеть': 2,
    'сделать подарок': 5,
    'сделать массаж': 5,
    'приготовить любимое блюдо': 4,
    'накрасить': 3,
    'нарисовать портрет': 4
}


SPECIAL_ACTIONS = {
    'date': {
        'name': 'Свидание',
        'emoji': '💑',
        'energy': 10,
        'cooldown_hours': 12
    },
    'movie': {
        'name': 'Сходить в кино',
        'emoji': '🎬',
        'energy': 15,
        'cooldown_hours': 24
    },
    'restaurant': {
        'name': 'Сходить в ресторан',
        'emoji': '🍽️',
        'energy': 20,
        'cooldown_hours': 24
    },
    'vacation': {
        'name': 'Поехать в отпуск',
        'emoji': '✈️',
        'energy': 30,
        'cooldown_hours': 168
    }
}

INTIMATE_COMMAND_ROLES = {
    'сделать минет': {
        'requires_user_role': ['sub', 'switch'],
        'requires_partner_gender': ['male']
    },
    'сделать куни': {
        'requires_user_role': ['sub', 'switch'],
        'requires_partner_gender': ['female']
    },
    'пососать грудь': {
        'requires_partner_gender': ['female']
    },
    'заняться сексом': {
        'requires_user_role': ['dom', 'sub', 'switch'],
        'requires_partner_role': ['dom', 'sub', 'switch']
    }
}


class RelationshipDB:
    def __init__(self, db_path: str = 'relationships.db'):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()

        c.execute('''
            CREATE TABLE IF NOT EXISTS relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                partner_id INTEGER NOT NULL,
                status TEXT DEFAULT 'active',
                level INTEGER DEFAULT 1,
                energy INTEGER DEFAULT 50,
                max_energy INTEGER DEFAULT 350,
                user_gender TEXT DEFAULT 'male',
                user_role TEXT DEFAULT 'switch',
                partner_gender TEXT DEFAULT 'female',
                partner_role TEXT DEFAULT 'switch',
                last_energy_decay TEXT,
                last_special_action TEXT,
                created_at TEXT,
                updated_at TEXT,
                ended_at TEXT,
                married_at TEXT,
                UNIQUE(user_id, partner_id)
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS relationship_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                partner_id INTEGER,
                action TEXT,
                details TEXT,
                timestamp TEXT
            )
        ''')

        c.execute('''
            CREATE TABLE IF NOT EXISTS relationship_requests (
                request_id TEXT PRIMARY KEY,
                from_user_id INTEGER,
                to_user_id INTEGER,
                status TEXT DEFAULT 'pending',
                created_at TEXT
            )
        ''')

        migrations = [
            "ALTER TABLE relationships ADD COLUMN energy INTEGER DEFAULT 50",
            "ALTER TABLE relationships ADD COLUMN max_energy INTEGER DEFAULT 350",
            "ALTER TABLE relationships ADD COLUMN user_gender TEXT DEFAULT 'male'",
            "ALTER TABLE relationships ADD COLUMN user_role TEXT DEFAULT 'switch'",
            "ALTER TABLE relationships ADD COLUMN partner_gender TEXT DEFAULT 'female'",
            "ALTER TABLE relationships ADD COLUMN partner_role TEXT DEFAULT 'switch'",
            "ALTER TABLE relationships ADD COLUMN last_energy_decay TEXT",
            "ALTER TABLE relationships ADD COLUMN last_special_action TEXT",
            "ALTER TABLE relationships ADD COLUMN married_at TEXT",
        ]

        for sql in migrations:
            try:
                c.execute(sql)
            except sqlite3.OperationalError:
                pass

        conn.commit()
        conn.close()
        logger.info("✅ База данных отношений инициализирована")

    def has_active_relationship(self, user_id: int) -> bool:
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''
            SELECT 1 FROM relationships
            WHERE (user_id = ? OR partner_id = ?)
            AND status = 'active'
            LIMIT 1
        ''', (user_id, user_id))
        result = c.fetchone()
        conn.close()
        return result is not None

    def get_relationship(self, user_id: int) -> Optional[dict]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('''
            SELECT * FROM relationships
            WHERE (user_id = ? OR partner_id = ?)
            AND status = 'active'
            LIMIT 1
        ''', (user_id, user_id))
        row = c.fetchone()
        conn.close()

        if not row:
            return None

        is_user_first = (row['user_id'] == user_id)
        partner_id = row['partner_id'] if is_user_first else row['user_id']

        return {
            'id': row['id'],
            'user_id': user_id,
            'partner_id': partner_id,
            'status': row['status'],
            'level': row['level'] if row['level'] is not None else 1,
            'energy': row['energy'] if row['energy'] is not None else START_ENERGY,
            'max_energy': row['max_energy'] if row['max_energy'] is not None else MAX_ENERGY,
            'my_gender': row['user_gender'] if is_user_first else row['partner_gender'],
            'my_role': row['user_role'] if is_user_first else row['partner_role'],
            'partner_gender': row['partner_gender'] if is_user_first else row['user_gender'],
            'partner_role': row['partner_role'] if is_user_first else row['user_role'],
            'last_energy_decay': row['last_energy_decay'],
            'last_special_action': row['last_special_action'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at'],
            'ended_at': row['ended_at'],
            'married_at': row['married_at']
        }

    def create_relationship(self, user1_id: int, user2_id: int) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()


            c.execute('''
                SELECT level FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'ended'
                LIMIT 1
            ''', (user1_id, user2_id, user2_id, user1_id))
            old_rel = c.fetchone()

            if old_rel:

                old_level = old_rel[0] if old_rel[0] is not None else 1
                c.execute('''
                    UPDATE relationships
                    SET status = 'active',
                        level = ?,
                        energy = ?,
                        last_energy_decay = ?,
                        ended_at = NULL,
                        updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'ended'
                ''', (old_level, START_ENERGY, now, now, user1_id, user2_id, user2_id, user1_id))

                c.execute('''
                    INSERT INTO relationship_history
                    (user_id, partner_id, action, details, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user1_id, user2_id, 'restore', f'Отношения восстановлены с уровня {old_level}', now))
            else:

                c.execute('''
                    INSERT INTO relationships
                    (user_id, partner_id, status, level, energy, max_energy,
                     last_energy_decay, created_at, updated_at)
                    VALUES (?, ?, 'active', 1, ?, ?, ?, ?, ?)
                ''', (user1_id, user2_id, START_ENERGY, MAX_ENERGY, now, now, now))

                c.execute('''
                    INSERT INTO relationship_history
                    (user_id, partner_id, action, details, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user1_id, user2_id, 'create', 'Начало отношений', now))

            conn.commit()
            conn.close()
            logger.info(f"✅ Созданы/восстановлены отношения: {user1_id} + {user2_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка создания отношений: {e}")
            return False

    def end_relationship(self, user_id: int) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                UPDATE relationships
                SET status = 'ended', ended_at = ?, updated_at = ?
                WHERE (user_id = ? OR partner_id = ?)
                AND status = 'active'
            ''', (now, now, user_id, user_id))

            c.execute('''
                INSERT INTO relationship_history
                (user_id, partner_id, action, details, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, 0, 'end', 'Отношения завершены', now))

            conn.commit()
            conn.close()
            logger.info(f"✅ Завершены отношения пользователя {user_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка завершения отношений: {e}")
            return False

    def set_gender(self, user_id: int, partner_id: int, gender: str) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                SELECT user_id FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user_id, partner_id, partner_id, user_id))
            row = c.fetchone()

            if not row:
                conn.close()
                return False

            is_user_first = (row[0] == user_id)

            if is_user_first:
                c.execute('''
                    UPDATE relationships
                    SET user_gender = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (gender, now, user_id, partner_id, partner_id, user_id))
            else:
                c.execute('''
                    UPDATE relationships
                    SET partner_gender = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (gender, now, user_id, partner_id, partner_id, user_id))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка установки пола: {e}")
            return False

    def set_role(self, user_id: int, partner_id: int, role: str) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                SELECT user_id FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user_id, partner_id, partner_id, user_id))
            row = c.fetchone()

            if not row:
                conn.close()
                return False

            is_user_first = (row[0] == user_id)

            if is_user_first:
                c.execute('''
                    UPDATE relationships
                    SET user_role = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (role, now, user_id, partner_id, partner_id, user_id))
            else:
                c.execute('''
                    UPDATE relationships
                    SET partner_role = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (role, now, user_id, partner_id, partner_id, user_id))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка установки роли: {e}")
            return False

    def add_energy(self, user1_id: int, user2_id: int, amount: int) -> Tuple[bool, int]:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                SELECT energy, max_energy FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user1_id, user2_id, user2_id, user1_id))
            row = c.fetchone()

            if not row:
                conn.close()
                return False, 0

            current_energy = row[0] if row[0] is not None else START_ENERGY
            max_energy = row[1] if row[1] is not None else MAX_ENERGY
            new_energy = min(current_energy + amount, max_energy)

            c.execute('''
                UPDATE relationships
                SET energy = ?, updated_at = ?
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
            ''', (new_energy, now, user1_id, user2_id, user2_id, user1_id))

            conn.commit()
            conn.close()
            return True, new_energy
        except Exception as e:
            logger.error(f"❌ Ошибка добавления энергии: {e}")
            return False, 0

    def check_special_cooldown(self, user1_id: int, user2_id: int, action_type: str) -> Optional[timedelta]:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute('''
                SELECT last_special_action FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user1_id, user2_id, user2_id, user1_id))
            row = c.fetchone()
            conn.close()

            if not row or not row[0]:
                return None

            try:
                data = json.loads(row[0])
            except Exception:
                return None

            if action_type not in data:
                return None

            last_time = datetime.fromisoformat(data[action_type])
            cooldown_hours = SPECIAL_ACTIONS.get(action_type, {}).get('cooldown_hours', 24)
            cooldown = timedelta(hours=cooldown_hours)
            passed = datetime.now() - last_time

            if passed < cooldown:
                return cooldown - passed

            return None
        except Exception as e:
            logger.error(f"❌ Ошибка проверки кулдауна: {e}")
            return None

    def update_special_cooldown(self, user1_id: int, user2_id: int, action_type: str) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                SELECT last_special_action FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user1_id, user2_id, user2_id, user1_id))
            row = c.fetchone()

            data = {}
            if row and row[0]:
                try:
                    data = json.loads(row[0])
                except Exception:
                    data = {}

            data[action_type] = now
            json_data = json.dumps(data)

            c.execute('''
                UPDATE relationships
                SET last_special_action = ?, updated_at = ?
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
            ''', (json_data, now, user1_id, user2_id, user2_id, user1_id))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка обновления кулдауна: {e}")
            return False

    def process_energy_decay(self, user1_id: int, user2_id: int) -> Tuple[bool, int, bool]:

        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now()
            now_iso = now.isoformat()

            c.execute('''
                SELECT energy, last_energy_decay FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user1_id, user2_id, user2_id, user1_id))
            row = c.fetchone()

            if not row:
                conn.close()
                return False, 0, False

            current_energy = row[0] if row[0] is not None else START_ENERGY
            last_decay = row[1]

            if not last_decay:
                c.execute('''
                    UPDATE relationships
                    SET last_energy_decay = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (now_iso, now_iso, user1_id, user2_id, user2_id, user1_id))
                conn.commit()
                conn.close()
                return True, current_energy, False

            last_decay_time = datetime.fromisoformat(last_decay)
            passed_seconds = (now - last_decay_time).total_seconds()
            periods = int(passed_seconds // 86400)

            if periods <= 0:
                conn.close()
                return True, current_energy, False

            new_energy = max(0, current_energy - periods * ENERGY_DECAY_PER_DAY)
            relationship_ended = (new_energy == 0)

            if relationship_ended:
                c.execute('''
                    UPDATE relationships
                    SET energy = 0, status = 'ended', ended_at = ?, last_energy_decay = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (now_iso, now_iso, now_iso, user1_id, user2_id, user2_id, user1_id))

                c.execute('''
                    INSERT INTO relationship_history
                    (user_id, partner_id, action, details, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user1_id, user2_id, 'end', 'Отношения закончились из-за исчерпания энергии', now_iso))
            else:
                c.execute('''
                    UPDATE relationships
                    SET energy = ?, last_energy_decay = ?, updated_at = ?
                    WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                    AND status = 'active'
                ''', (new_energy, now_iso, now_iso, user1_id, user2_id, user2_id, user1_id))

            conn.commit()
            conn.close()
            return True, new_energy, relationship_ended
        except Exception as e:
            logger.error(f"❌ Ошибка снижения энергии: {e}")
            return False, 0, False

    def check_auto_level_up(self, user1_id: int, user2_id: int) -> Tuple[bool, int, bool]:

        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                SELECT level, energy FROM relationships
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
                LIMIT 1
            ''', (user1_id, user2_id, user2_id, user1_id))
            row = c.fetchone()

            if not row:
                conn.close()
                return False, 0, False

            current_level = row[0]
            current_energy = row[1] if row[1] is not None else START_ENERGY


            if current_level >= 7:
                conn.close()
                return True, current_level, False

            threshold = LEVEL_ENERGY_THRESHOLDS.get(current_level, 999)

            if current_energy < threshold:
                conn.close()
                return True, current_level, False

            new_level = current_level + 1

            c.execute('''
                UPDATE relationships
                SET level = ?, energy = ?, updated_at = ?
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
            ''', (new_level, START_ENERGY, now, user1_id, user2_id, user2_id, user1_id))

            c.execute('''
                INSERT INTO relationship_history
                (user_id, partner_id, action, details, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (user1_id, user2_id, 'level_up', f'Автоматическое повышение до уровня {new_level}', now))

            conn.commit()
            conn.close()
            return True, new_level, True
        except Exception as e:
            logger.error(f"❌ Ошибка автоповышения: {e}")
            return False, 0, False

    def set_level(self, user1_id: int, user2_id: int, new_level: int) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            married_at = now if new_level == 9 else None

            c.execute('''
                UPDATE relationships
                SET level = ?, energy = ?, updated_at = ?, married_at = ?
                WHERE ((user_id = ? AND partner_id = ?) OR (user_id = ? AND partner_id = ?))
                AND status = 'active'
            ''', (new_level, START_ENERGY, now, married_at, user1_id, user2_id, user2_id, user1_id))

            action_name = 'помолвка' if new_level == 8 else 'брак' if new_level == 9 else f'уровень {new_level}'

            c.execute('''
                INSERT INTO relationship_history
                (user_id, partner_id, action, details, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (user1_id, user2_id, 'level_up', action_name, now))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка установки уровня: {e}")
            return False

    def save_request(self, request_id: str, from_user_id: int, to_user_id: int) -> bool:
        try:
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            now = datetime.now().isoformat()

            c.execute('''
                INSERT OR REPLACE INTO relationship_requests
                (request_id, from_user_id, to_user_id, status, created_at)
                VALUES (?, ?, ?, 'pending', ?)
            ''', (request_id, from_user_id, to_user_id, now))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения запроса: {e}")
            return False

class RelationshipSystem:
    def __init__(self, bot_token: str = None):
        self.db = RelationshipDB()
        self.bot_token = bot_token
        self.active_requests = {}
        self.application = None
        logger.info("🚀 Система отношений инициализирована")

    def check_command_available(self, user_id: int, command_name: str, target_id: int = None) -> Tuple[bool, str]:
        if command_name not in INTIMATE_COMMAND_ROLES:
            return True, ""

        rel = self.db.get_relationship(user_id)
        if not rel:
            return True, ""

        if target_id is not None and rel['partner_id'] != target_id:
            return True, ""

        rules = INTIMATE_COMMAND_ROLES[command_name]

        if 'requires_user_role' in rules:
            if rel['my_role'] not in rules['requires_user_role']:
                role_names = {'dom': 'доминант', 'sub': 'принимающий', 'switch': 'универсал'}
                return False, (
                    f"❌ Эта команда доступна только для ролей: {', '.join(rules['requires_user_role'])}.\n"
                    f"Твоя роль: {role_names.get(rel['my_role'], rel['my_role'])}.\n"
                    f"Изменить роль: /setrole"
                )

        if 'requires_partner_gender' in rules:
            if rel['partner_gender'] not in rules['requires_partner_gender']:
                gender_names = {'male': 'мужчина', 'female': 'женщина'}
                return False, (
                    f"❌ Эту команду можно использовать только если партнёр: {', '.join(rules['requires_partner_gender'])}.\n"
                    f"Пол партнёра: {gender_names.get(rel['partner_gender'], rel['partner_gender'])}.\n"
                    f"Партнёр может изменить пол: /setgender"
                )

        if 'requires_partner_role' in rules:
            if rel['partner_role'] not in rules['requires_partner_role']:
                return False, (
                    f"❌ Роль партнёра не подходит для этой команды.\n"
                    f"Партнёр может изменить роль: /setrole"
                )

        return True, ""

    async def on_rp_action(self, user_id: int, partner_id: int, action_name: str) -> Optional[str]:
        rel = self.db.get_relationship(user_id)

        if not rel or rel['partner_id'] != partner_id:
            return None

        success, current_energy, ended = self.db.process_energy_decay(user_id, partner_id)

        if ended:
            return (
                "💔 *Отношения закончились!*\n\n"
                "Энергия полностью исчерпана.\n"
                "Вы можете восстановить их командой /createpair @username"
            )

        energy_gain = NORMAL_ACTIONS_ENERGY.get(action_name, 1)
        success, new_energy = self.db.add_energy(user_id, partner_id, energy_gain)

        if not success:
            return None

        success, new_level, leveled_up = self.db.check_auto_level_up(user_id, partner_id)

        if leveled_up:
            new_energy = START_ENERGY

        messages = [f"💖 +{energy_gain} энергии ({new_energy}/{MAX_ENERGY})"]

        if leveled_up:
            level_text = RELATIONSHIP_LEVELS.get(new_level, f"Уровень {new_level}")

            if new_level == 6:
                messages.append(
                    f"💕 Ваши отношения повышены до: *{level_text}*!\n\n"
                    f"🔀 Теперь развилка:\n"
                    f"• Сделать /propose → 💍 Помолвка\n"
                    f"• Или копить сердечки дальше → 💝 Вечная любовь"
                )
            else:
                messages.append(f"💕 Ваши отношения повышены до: *{level_text}*!")

        return "\n\n".join(messages)

    async def start_relationship(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user

        if not context.args or not context.args[0].startswith('@'):
            await update.message.reply_text(
                "❌ Укажите пользователя: `/createpair @username`",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        target_mention = context.args[0]
        target_id = await self._get_user_id_by_mention(target_mention)

        if not target_id:
            await update.message.reply_text("❌ Пользователь не найден")
            return

        if target_id == user.id:
            await update.message.reply_text("❌ Нельзя начать отношения с самим собой!")
            return

        await self._create_relationship_request(update, context, user.id, target_id, target_mention)

    async def my_relationships(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text(
                "💔 У вас пока нет активных отношений.\n\n"
                "Чтобы создать отношения, используйте:\n"
                "`/createpair @username`",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        success, current_energy, ended = self.db.process_energy_decay(user.id, rel['partner_id'])

        if ended:
            await update.message.reply_text(
                "💔 *Ваши отношения закончились!*\n\n"
                "Энергия полностью исчерпана.\n"
                "Вы можете восстановить их командой /createpair @username",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        success, new_level, leveled_up = self.db.check_auto_level_up(user.id, rel['partner_id'])
        rel = self.db.get_relationship(user.id)

        partner_name = await self._get_username_by_id(rel['partner_id'])
        level_text = RELATIONSHIP_LEVELS.get(rel['level'], f"Уровень {rel['level']}")

        gender_names = {'male': '👨 Мужчина', 'female': '👩 Женщина'}
        role_names = {'dom': '🔥 Доминант', 'sub': '🌸 Принимающий', 'switch': '🔄 Универсал'}

        try:
            level = int(rel.get('level') or 1)
        except Exception:
            level = 1

        try:
            energy = int(rel.get('energy') or START_ENERGY)
        except Exception:
            energy = START_ENERGY

        if level < 6:
            threshold = LEVEL_ENERGY_THRESHOLDS.get(level, MAX_ENERGY)
            try:
                remaining = max(0, int(threshold) - energy)
            except Exception:
                remaining = 0
            progress = f"⚡ *До следующего уровня:* {remaining} ❤️"

        elif level == 6:
            progress = (
                "🔀 *Развилка!*\n"
                "• `/propose` → 💍 Помолвка\n"
                f"• Или наберите {LEVEL_ENERGY_THRESHOLDS.get(6, MAX_ENERGY)} ❤️ → уровень 7"
            )

        elif level == 7:
            progress = "💍 Можно сделать предложение: `/propose`"

        elif level == 8:
            progress = "👰 Можно пожениться: `/marry`"

        else:
            if rel.get('married_at'):
                try:
                    married_dt = datetime.fromisoformat(rel['married_at'])
                    married_date = married_dt.strftime('%d.%m.%Y')
                    days_married = (datetime.now() - married_dt).days
                    progress = f"💒 В браке с {married_date} ({days_married} дней)"
                except Exception:
                    progress = "💒 В браке"
            else:
                progress = "💒 В браке"

        filled = max(0, min(MAX_ENERGY, energy)) // 25
        empty = max(0, (MAX_ENERGY // 25) - filled)
        energy_bar = "❤️" * filled + "🖤" * empty

        try:
            created = datetime.fromisoformat(rel['created_at']) if rel['created_at'] else datetime.now()
            days_together = (datetime.now() - created).days
        except Exception:
            days_together = 0

        text = (
            f"💕 *ВАШИ ОТНОШЕНИЯ*\n\n"
            f"👤 *Партнёр:* {partner_name}\n"
            f"💞 *Уровень:* {level_text}\n"
            f"📅 *Вместе дней:* {days_together}\n\n"
            f"⚧ *Ваш пол:* {gender_names.get(rel['my_gender'], rel['my_gender'])}\n"
            f"🎭 *Ваша роль:* {role_names.get(rel['my_role'], rel['my_role'])}\n"
            f"⚧ *Пол партнёра:* {gender_names.get(rel['partner_gender'], rel['partner_gender'])}\n"
            f"🎭 *Роль партнёра:* {role_names.get(rel['partner_role'], rel['partner_role'])}\n\n"
            f"💖 *Энергия:* {rel['energy']}/{MAX_ENERGY}\n"
            f"{energy_bar}\n\n"
            f"{progress}\n\n"
            f"*Команды:*\n"
            f"• /end_rel - завершить отношения\n"
            f"• /setgender - изменить пол\n"
            f"• /setrole - изменить роль\n"
            f"• /propose - предложение (уровень 6+)\n"
            f"• /marry - брак (уровень 8)\n"
            f"• /divorce - развод (уровень 9)\n"
            f"• /relstats - статистика\n"
            f"• /date /movie /restaurant /vacation - особые действия"
        )

        if leveled_up:
            new_level_text = RELATIONSHIP_LEVELS.get(new_level, f"Уровень {new_level}")
            text += f"\n\n🎉 *АВТОПОВЫШЕНИЕ!* Новый уровень: {new_level_text}"

        try:
            safe_text = text.replace("_", "\\_")
            await update.message.reply_text(safe_text, parse_mode=ParseMode.MARKDOWN)
        except Exception as e:
            logger.error(f"Ошибка Markdown в /my_rels: {e}")
            await update.message.reply_text(text)

    async def end_relationship_all(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user

        if not self.db.has_active_relationship(user.id):
            await update.message.reply_text("❌ У вас нет активных отношений")
            return

        keyboard = [[
            InlineKeyboardButton("✅ Да, завершить", callback_data="end_all_confirm"),
            InlineKeyboardButton("❌ Отмена", callback_data="end_all_cancel")
        ]]

        await update.message.reply_text(
            "⚠️ *Вы уверены?*\n\n"
            "Это действие завершит ваши отношения.\n"
            "Вы сможете восстановить их позже командой /createpair @username",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    async def propose(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        partner_id = rel['partner_id']
        current_level = rel['level']

        if current_level < 6:
            await update.message.reply_text("❌ Для предложения помолвки нужен уровень 6 (Пара).")
            return

        if current_level >= 8:
            await update.message.reply_text("❌ Вы уже помолвлены или в браке.")
            return

        request_id = hashlib.md5(
            f"{datetime.now().timestamp()}{random.random()}".encode()
        ).hexdigest()[:10]

        self.active_requests[request_id] = {
            'type': 'level_up',
            'from_user_id': user.id,
            'to_user_id': partner_id,
            'target_level': 8,
            'action': 'помолвка',
            'timestamp': datetime.now()
        }

        keyboard = [[
            InlineKeyboardButton("✅ Согласен(на)", callback_data=f"level_yes_{request_id}"),
            InlineKeyboardButton("❌ Отказ", callback_data=f"level_no_{request_id}")
        ]]

        partner_mention = await self._get_username_by_id(partner_id)

        await update.message.reply_text(
            f"💍 {user.first_name} предлагает {partner_mention} помолвку!\n\n"
            f"Согласны?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    async def marry(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        partner_id = rel['partner_id']
        current_level = rel['level']

        if current_level < 8:
            await update.message.reply_text("❌ Для брака нужен уровень 8 (Помолвка).")
            return

        if current_level >= 9:
            await update.message.reply_text("❌ Вы уже в браке.")
            return

        request_id = hashlib.md5(
            f"{datetime.now().timestamp()}{random.random()}".encode()
        ).hexdigest()[:10]

        self.active_requests[request_id] = {
            'type': 'level_up',
            'from_user_id': user.id,
            'to_user_id': partner_id,
            'target_level': 9,
            'action': 'брак',
            'timestamp': datetime.now()
        }

        keyboard = [[
            InlineKeyboardButton("✅ Согласен(на)", callback_data=f"level_yes_{request_id}"),
            InlineKeyboardButton("❌ Отказ", callback_data=f"level_no_{request_id}")
        ]]

        partner_mention = await self._get_username_by_id(partner_id)

        await update.message.reply_text(
            f"👰 {user.first_name} предлагает {partner_mention} вступить в брак!\n\n"
            f"Согласны?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    async def divorce(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        if rel['level'] < 9:
            await update.message.reply_text("❌ Вы не в браке. Используйте /end_rel.")
            return

        partner_name = await self._get_username_by_id(rel['partner_id'])

        keyboard = [[
            InlineKeyboardButton("💔 Да, развестись", callback_data="divorce_confirm"),
            InlineKeyboardButton("❌ Отмена", callback_data="divorce_cancel")
        ]]

        await update.message.reply_text(
            f"💔 *РАЗВОД*\n\n"
            f"Вы действительно хотите развестись с {partner_name}?\n"
            f"Это действие необратимо.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    async def rel_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        success, current_energy, ended = self.db.process_energy_decay(user.id, rel['partner_id'])

        if ended:
            await update.message.reply_text(
                "💔 *Ваши отношения закончились!*\n\n"
                "Энергия полностью исчерпана.\n"
                "Вы можете восстановить их командой /createpair @username",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        rel = self.db.get_relationship(user.id)
        partner_name = await self._get_username_by_id(rel['partner_id'])
        level_text = RELATIONSHIP_LEVELS.get(rel['level'], f"Уровень {rel['level']}")

        try:
            created = datetime.fromisoformat(rel['created_at']) if rel.get('created_at') else datetime.now()
            days_together = (datetime.now() - created).days
        except Exception:
            days_together = 0

        text = (
            f"📊 *Статистика отношений*\n\n"
            f"👤 *Партнёр:* {partner_name}\n"
            f"💞 *Уровень:* {level_text}\n"
            f"📅 *Вместе дней:* {days_together}\n"
            f"💖 *Энергия:* {rel['energy']}/{MAX_ENERGY}\n"
        )

        if rel['level'] < 7:
            threshold = LEVEL_ENERGY_THRESHOLDS.get(rel['level'], MAX_ENERGY)
            text += f"⚡ *Энергии до следующего уровня:* {max(0, threshold - rel['energy'])}\n"

        if rel['married_at']:
            try:
                married_date = datetime.fromisoformat(rel['married_at']).strftime('%d.%m.%Y')
                text += f"💒 *Дата свадьбы:* {married_date}\n"
            except Exception:
                text += "💒 *Дата свадьбы:* неизвестно\n"

        text += "\n*Особые действия:*\n"

        for action_key, action_data in SPECIAL_ACTIONS.items():
            cooldown = self.db.check_special_cooldown(user.id, rel['partner_id'], action_key)
            if cooldown:
                hours = int(cooldown.total_seconds() // 3600)
                minutes = int((cooldown.total_seconds() % 3600) // 60)
                text += f"{action_data['emoji']} {action_data['name']}: ⏰ {hours}ч {minutes}мин\n"
            else:
                text += f"{action_data['emoji']} {action_data['name']}: ✅ доступно\n"

        try:
            safe_text = text.replace("_", "\\_")
            await update.message.reply_text(safe_text, parse_mode=ParseMode.MARKDOWN)
        except Exception as e:
            logger.error(f"Ошибка Markdown в /relstats: {e}")
            await update.message.reply_text(text)

    async def set_gender(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        if not context.args:
            keyboard = [[
                InlineKeyboardButton("👨 Мужчина", callback_data="gender_male"),
                InlineKeyboardButton("👩 Женщина", callback_data="gender_female")
            ]]

            gender_names = {'male': '👨 Мужчина', 'female': '👩 Женщина'}

            await update.message.reply_text(
                f"⚧ *Выберите ваш пол:*\n\n"
                f"Текущий пол: {gender_names.get(rel['my_gender'], rel['my_gender'])}",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

        gender = context.args[0].lower()

        if gender not in ['male', 'female']:
            await update.message.reply_text(
                "❌ Используйте: `/setgender male` или `/setgender female`",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        if self.db.set_gender(user.id, rel['partner_id'], gender):
            gender_names = {'male': '👨 Мужчина', 'female': '👩 Женщина'}
            await update.message.reply_text(
                f"✅ *Ваш пол установлен:* {gender_names.get(gender, gender)}",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text("❌ Ошибка при установке пола.")

    async def set_role(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        if not context.args:
            keyboard = [
                [InlineKeyboardButton("🔥 Доминант", callback_data="role_dom")],
                [InlineKeyboardButton("🌸 Принимающий", callback_data="role_sub")],
                [InlineKeyboardButton("🔄 Универсал", callback_data="role_switch")]
            ]

            role_names = {'dom': '🔥 Доминант', 'sub': '🌸 Принимающий', 'switch': '🔄 Универсал'}

            await update.message.reply_text(
                f"🎭 *Выберите вашу роль:*\n\n"
                f"Текущая роль: {role_names.get(rel['my_role'], rel['my_role'])}",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return

        role = context.args[0].lower()

        if role not in ['dom', 'sub', 'switch']:
            await update.message.reply_text(
                "❌ Используйте: `/setrole dom`, `/setrole sub` или `/setrole switch`",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        if self.db.set_role(user.id, rel['partner_id'], role):
            role_names = {'dom': '🔥 Доминант', 'sub': '🌸 Принимающий', 'switch': '🔄 Универсал'}
            await update.message.reply_text(
                f"✅ *Ваша роль установлена:* {role_names.get(role, role)}",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text("❌ Ошибка при установке роли.")

    async def special_action(self, update: Update, context: ContextTypes.DEFAULT_TYPE, action_type: str):
        user = update.effective_user

        if action_type not in SPECIAL_ACTIONS:
            await update.message.reply_text("❌ Неизвестная команда.")
            return

        rel = self.db.get_relationship(user.id)

        if not rel:
            await update.message.reply_text("❌ У вас нет отношений.")
            return

        success, current_energy, ended = self.db.process_energy_decay(user.id, rel['partner_id'])

        if ended:
            await update.message.reply_text(
                "💔 *Ваши отношения закончились!*\n\n"
                "Энергия полностью исчерпана.\n"
                "Вы можете восстановить их командой /createpair @username",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        cooldown = self.db.check_special_cooldown(user.id, rel['partner_id'], action_type)

        if cooldown:
            hours = int(cooldown.total_seconds() // 3600)
            minutes = int((cooldown.total_seconds() % 3600) // 60)
            await update.message.reply_text(
                f"⏰ *Кулдаун!*\n\n"
                f"Подождите ещё {hours}ч {minutes}мин.",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        action = SPECIAL_ACTIONS[action_type]
        partner_name = await self._get_username_by_id(rel['partner_id'])

        success, new_energy = self.db.add_energy(user.id, rel['partner_id'], action['energy'])

        if not success:
            await update.message.reply_text("❌ Ошибка при добавлении энергии.")
            return

        self.db.update_special_cooldown(user.id, rel['partner_id'], action_type)

        success, new_level, leveled_up = self.db.check_auto_level_up(user.id, rel['partner_id'])

        if leveled_up:
            new_energy = START_ENERGY

        text = (
            f"{action['emoji']} *{action['name']}!*\n\n"
            f"Вы и {partner_name} провели время вместе!\n"
            f"💖 +{action['energy']} энергии\n"
            f"⚡ Текущая энергия: {new_energy}/{MAX_ENERGY}"
        )

        if leveled_up:
            level_text = RELATIONSHIP_LEVELS.get(new_level, f"Уровень {new_level}")

            if new_level == 6:
                text += (
                    f"\n\n🎉 *АВТОПОВЫШЕНИЕ!* Новый уровень: {level_text}\n"
                    f"🔀 Теперь вы можете сделать /propose или копить сердечки дальше."
                )
            else:
                text += f"\n\n🎉 *АВТОПОВЫШЕНИЕ!* Новый уровень: {level_text}"

        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

    async def date_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.special_action(update, context, 'date')

    async def movie_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.special_action(update, context, 'movie')

    async def restaurant_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.special_action(update, context, 'restaurant')

    async def vacation_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await self.special_action(update, context, 'vacation')

    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        user = query.from_user
        data = query.data

        await query.answer()


        if data.startswith("gender_"):
            gender = data[7:]
            rel = self.db.get_relationship(user.id)

            if not rel:
                await query.edit_message_text("❌ У вас нет отношений.")
                return

            if self.db.set_gender(user.id, rel['partner_id'], gender):
                gender_names = {'male': '👨 Мужчина', 'female': '👩 Женщина'}
                await query.edit_message_text(
                    f"✅ *Ваш пол установлен:* {gender_names.get(gender, gender)}",
                    parse_mode=ParseMode.MARKDOWN
                )
            else:
                await query.edit_message_text("❌ Ошибка при установке пола.")
            return


        if data.startswith("role_"):
            role = data[5:]
            rel = self.db.get_relationship(user.id)

            if not rel:
                await query.edit_message_text("❌ У вас нет отношений.")
                return

            if self.db.set_role(user.id, rel['partner_id'], role):
                role_names = {'dom': '🔥 Доминант', 'sub': '🌸 Принимающий', 'switch': '🔄 Универсал'}
                await query.edit_message_text(
                    f"✅ *Ваша роль установлена:* {role_names.get(role, role)}",
                    parse_mode=ParseMode.MARKDOWN
                )
            else:
                await query.edit_message_text("❌ Ошибка при установке роли.")
            return


        if data == "end_all_confirm":
            self.db.end_relationship(user.id)
            await query.edit_message_text(
                "✅ *Отношения завершены.*\n\n"
                "Вы можете восстановить их позже командой /createpair @username",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        if data == "end_all_cancel":
            await query.edit_message_text("❌ Отменено")
            return


        if data == "divorce_confirm":
            rel = self.db.get_relationship(user.id)

            if not rel:
                await query.edit_message_text("❌ Отношения уже завершены.")
                return

            partner_name = await self._get_username_by_id(rel['partner_id'])
            self.db.end_relationship(user.id)

            await query.edit_message_text(
                f"💔 *Вы развелись с {partner_name}*",
                parse_mode=ParseMode.MARKDOWN
            )

            try:
                await context.bot.send_message(
                    rel['partner_id'],
                    f"💔 {user.first_name} развёлся с вами."
                )
            except Exception:
                pass
            return

        if data == "divorce_cancel":
            await query.edit_message_text("❌ Развод отменён")
            return


        if data.startswith("rel_yes_"):
            request_id = data[8:]

            if request_id not in self.active_requests:
                await query.edit_message_text("❌ Запрос устарел или не найден")
                return

            request = self.active_requests[request_id]

            if user.id != request['to_user_id']:
                await query.answer("❌ Это не ваш запрос!", show_alert=True)
                return

            success = self.db.create_relationship(request['from_user_id'], request['to_user_id'])

            if success:
                rel = self.db.get_relationship(request['from_user_id'])
                level_text = RELATIONSHIP_LEVELS.get(rel['level'], f"Уровень {rel['level']}")

                from_name = await self._get_username_by_id(request['from_user_id'])
                to_name = await self._get_username_by_id(request['to_user_id'])

                if rel['level'] > 1:
                    await query.edit_message_text(
                        f"🎉 *ОТНОШЕНИЯ ВОССТАНОВЛЕНЫ!*\n\n"
                        f"👤 *Партнёры:* {from_name} и {to_name}\n"
                        f"💕 *Уровень:* {level_text}\n"
                        f"💖 *Энергия:* {START_ENERGY}/{MAX_ENERGY}",
                        parse_mode=ParseMode.MARKDOWN
                    )
                else:
                    await query.edit_message_text(
                        f"🎉 *ОТНОШЕНИЯ СОЗДАНЫ!*\n\n"
                        f"👤 *Партнёры:* {from_name} и {to_name}\n"
                        f"💕 *Уровень:* {level_text}\n"
                        f"💖 *Энергия:* {START_ENERGY}/{MAX_ENERGY}\n\n"
                        f"Установите пол и роль:\n"
                        f"• /setgender - выбрать пол\n"
                        f"• /setrole - выбрать роль",
                        parse_mode=ParseMode.MARKDOWN
                    )

                del self.active_requests[request_id]
            else:
                await query.edit_message_text("❌ Ошибка при создании отношений")
            return


        if data.startswith("rel_no_"):
            request_id = data[7:]

            if request_id not in self.active_requests:
                await query.edit_message_text("❌ Запрос устарел или не найден")
                return

            request = self.active_requests[request_id]

            if user.id != request['to_user_id']:
                await query.answer("❌ Это не ваш запрос!", show_alert=True)
                return

            await query.edit_message_text(
                "❌ *Запрос отклонён*",
                parse_mode=ParseMode.MARKDOWN
            )

            del self.active_requests[request_id]
            return


        if data.startswith("level_yes_"):
            request_id = data[10:]

            if request_id not in self.active_requests:
                await query.edit_message_text("❌ Запрос устарел.")
                return

            req = self.active_requests[request_id]

            if user.id != req['to_user_id']:
                await query.answer("❌ Это не ваш запрос!", show_alert=True)
                return

            success = self.db.set_level(req['from_user_id'], req['to_user_id'], req['target_level'])

            if success:
                new_level = req['target_level']
                level_text = RELATIONSHIP_LEVELS.get(new_level, f"Уровень {new_level}")

                if new_level == 9:
                    await query.edit_message_text(
                        f"👰💒 *СВАДЬБА!* 💒🤵\n\n"
                        f"🎉 Поздравляем! Вы теперь официально в браке!\n"
                        f"💍 Ваш новый статус: {level_text}\n\n"
                        f"🥂 Пусть ваша любовь будет вечной!",
                        parse_mode=ParseMode.MARKDOWN
                    )
                else:
                    await query.edit_message_text(
                        f"✅ *{req['action'].capitalize()} подтверждена!*\n\n"
                        f"🎉 Ваш новый уровень: {level_text}",
                        parse_mode=ParseMode.MARKDOWN
                    )

                try:
                    await context.bot.send_message(
                        req['from_user_id'],
                        f"✅ {req['action'].capitalize()} подтверждена! Новый уровень: {level_text}"
                    )
                except Exception:
                    pass
            else:
                await query.edit_message_text("❌ Ошибка при повышении уровня.")

            del self.active_requests[request_id]
            return


        if data.startswith("level_no_"):
            request_id = data[9:]

            if request_id not in self.active_requests:
                await query.edit_message_text("❌ Запрос устарел.")
                return

            req = self.active_requests[request_id]

            if user.id != req['to_user_id']:
                await query.answer("❌ Это не ваш запрос!", show_alert=True)
                return

            await query.edit_message_text(f"❌ {req['action'].capitalize()} отклонена.")

            del self.active_requests[request_id]
            return

        logger.warning(f"⚠️ Неизвестная кнопка в системе отношений: {data}")

    async def _get_user_id_by_mention(self, mention: str) -> Optional[int]:
        if not mention or not mention.startswith('@'):
            return None

        username = mention[1:].lower()

        if self.application:
            user_cache = self.application.bot_data.get('user_cache', {})
            if username in user_cache:
                return user_cache[username]

        try:
            from database import UserDatabase
            db = UserDatabase()
            user_data = db.get_user_by_username(username)
            if user_data:
                user_id = user_data['user_id']
                if self.application:
                    user_cache = self.application.bot_data.get('user_cache', {})
                    user_cache[username] = user_id
                    self.application.bot_data['user_cache'] = user_cache
                return user_id
        except Exception as e:
            logger.error(f"⚠️ Ошибка базы при поиске пользователя: {e}")

        try:
            if self.application:
                chat = await self.application.bot.get_chat(f"@{username}")
                if chat:
                    user_id = chat.id
                    if self.application:
                        user_cache = self.application.bot_data.get('user_cache', {})
                        user_cache[username] = user_id
                        self.application.bot_data['user_cache'] = user_cache
                    return user_id
        except Exception as e:
            logger.error(f"⚠️ Ошибка API при поиске пользователя: {e}")

        return None

    async def _get_username_by_id(self, user_id: int) -> str:
        if self.application:
            user_cache = self.application.bot_data.get('user_cache', {})
            for username, uid in user_cache.items():
                if uid == user_id:
                    return f"@{username}"

        try:
            from database import UserDatabase
            db = UserDatabase()
            user_data = db.get_user_by_id(user_id)
            if user_data and user_data.get('username'):
                return f"@{user_data['username']}"
            elif user_data and user_data.get('first_name'):
                return user_data['first_name']
        except Exception as e:
            logger.error(f"⚠️ Ошибка базы при получении имени: {e}")

        try:
            if self.application:
                chat = await self.application.bot.get_chat(user_id)
                if chat.username:
                    if self.application:
                        user_cache = self.application.bot_data.get('user_cache', {})
                        user_cache[chat.username.lower()] = user_id
                        self.application.bot_data['user_cache'] = user_cache
                    return f"@{chat.username}"
                elif chat.first_name:
                    return chat.first_name
        except Exception as e:
            logger.error(f"⚠️ Ошибка API при получении имени: {e}")

        return f"user_{user_id}"

    async def _create_relationship_request(self, update: Update, context,
                                           from_id: int, to_id: int,
                                           to_mention: str):
        if self.db.has_active_relationship(from_id):
            await update.message.reply_text(
                "❌ *У вас уже есть активные отношения*\n\n"
                "Завершите их командой /end_rel, чтобы создать новые.",
                parse_mode=ParseMode.MARKDOWN
            )
            return

        if self.db.has_active_relationship(to_id):
            await update.message.reply_text(
                f"❌ У пользователя {to_mention} уже есть активные отношения"
            )
            return

        request_id = hashlib.md5(
            f"{datetime.now().timestamp()}{random.random()}".encode()
        ).hexdigest()[:10]

        self.db.save_request(request_id, from_id, to_id)
        self.active_requests[request_id] = {
            'from_user_id': from_id,
            'to_user_id': to_id,
            'target_mention': to_mention,
            'timestamp': datetime.now()
        }

        keyboard = [[
            InlineKeyboardButton("✅ Да, согласен(а)", callback_data=f"rel_yes_{request_id}"),
            InlineKeyboardButton("❌ Нет, отказываюсь", callback_data=f"rel_no_{request_id}")
        ]]

        from_name = await self._get_username_by_id(from_id)

        try:
            await context.bot.send_message(
                chat_id=to_id,
                text=(
                    f"💕 *ЗАПРОС НА ОТНОШЕНИЯ*\n\n"
                    f"👤 *От:* {from_name}\n"
                    f"🎯 *Кому:* {to_mention}\n\n"
                    f"Вы согласны начать отношения?"
                ),
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

            await update.message.reply_text(
                f"✅ Запрос на отношения отправлен пользователю {to_mention}!\n"
                f"Ожидайте ответа 💕"
            )
        except Exception as e:
            logger.error(f"❌ Не удалось отправить запрос в ЛС: {e}")
            await update.message.reply_text(
                f"💕 *ЗАПРОС НА ОТНОШЕНИЯ*\n\n"
                f"👤 *От:* {from_name}\n"
                f"🎯 *Кому:* {to_mention}\n\n"
                f"{to_mention}, вы согласны начать отношения?",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )


    def get_handlers(self):
        return [
            CommandHandler("createpair", self.start_relationship),
            CommandHandler("my_rels", self.my_relationships),
            CommandHandler("end_rel", self.end_relationship_all),
            CommandHandler("propose", self.propose),
            CommandHandler("marry", self.marry),
            CommandHandler("divorce", self.divorce),
            CommandHandler("relstats", self.rel_stats),
            CommandHandler("setgender", self.set_gender),
            CommandHandler("setrole", self.set_role),
            CommandHandler("date", self.date_command),
            CommandHandler("movie", self.movie_command),
            CommandHandler("restaurant", self.restaurant_command),
            CommandHandler("vacation", self.vacation_command),
            CallbackQueryHandler(
                self.button_handler,
                pattern="^(end_|rel_|level_|divorce|gender_|role_)"
            )
        ]


def setup_relationship_system(application):
    rel_system = RelationshipSystem()
    rel_system.application = application

    for handler in rel_system.get_handlers():
        application.add_handler(handler)

    logger.info("✅ Система отношений успешно подключена")
    return rel_system
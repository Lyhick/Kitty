import hashlib
import random
from datetime import datetime, timedelta


def format_user_link(user_data: dict) -> str:
    user_id = user_data.get('user_id')
    username = user_data.get('username')
    first_name = user_data.get('first_name', 'Пользователь')
    safe_name = first_name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    if username:
        safe_uname = username.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        return f'<a href="https://t.me/{safe_uname}">{safe_name}</a>'
    else:
        return f'<a href="tg://user?id={user_id}">{safe_name}</a>'


def format_time_ago(last_seen_iso: str) -> str:
    if not last_seen_iso:
        return "неизвестно"
    try:
        last_seen = datetime.fromisoformat(last_seen_iso)
        now = datetime.now()
        delta = now - last_seen
        days = delta.days
        hours = delta.seconds // 3600
        minutes = (delta.seconds % 3600) // 60
        if days > 0:
            if days == 1:
                day_word = "день"
            elif 2 <= days <= 4:
                day_word = "дня"
            else:
                day_word = "дней"
            if hours > 0:
                return f"{days} {day_word} {hours} ч"
            return f"{days} {day_word}"
        elif hours > 0:
            return f"{hours} ч {minutes} мин"
        else:
            return f"{minutes} мин"
    except Exception:
        return "неизвестно"


def generate_request_id():
    return hashlib.md5(f"{datetime.now().timestamp()}{random.random()}".encode()).hexdigest()[:10]


def escape_markdown_v2(text):
    if not text:
        return text
    escape_chars = r'_*~`>#+-=|{}.!'
    result = []
    for char in text:
        if char in escape_chars:
            result.append('\\' + char)
        else:
            result.append(char)
    return ''.join(result)

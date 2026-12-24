import logging
from datetime import datetime, timedelta
from telegram import Update, LinkPreviewOptions
from telegram.constants import ParseMode
from database import UserDatabase
from utils import escape_markdown_v2

logger = logging.getLogger(__name__)


PERIODS = {
    'час': timedelta(hours=1),
    'день': timedelta(days=1),
    'неделя': timedelta(days=7),
    'месяц': timedelta(days=30),
    'год': timedelta(days=365),
    'всё время': None,
}


def count_activity(db: UserDatabase, user_id: int) -> dict:
    now = datetime.now()
    result = {}

    for name, delta in PERIODS.items():
        if delta is None:
            result[name] = db.count_actions_since(user_id, None)
        else:
            cutoff = (now - delta).isoformat()
            result[name] = db.count_actions_since(user_id, cutoff)

    return result


def build_report(target_user, row: dict, counts: dict, context) -> str:
    name = target_user.first_name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    user_id = target_user.id
    if target_user.username:
        safe_uname = target_user.username.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        uname_link = f'<a href="https://t.me/{safe_uname}">@{safe_uname}</a>'
    else:
        uname_link = f'<a href="tg://user?id={user_id}">{name}</a>'

    def format_date(iso_str, show_time=False):
        if not iso_str:
            return "неизвестно"
        try:
            dt = datetime.fromisoformat(iso_str)
            if show_time:
                return dt.strftime("%d.%m.%Y в %H:%M")
            return dt.strftime("%d.%m.%Y")
        except Exception:
            return iso_str[:10]

    reg_text = format_date(row.get('registered_at'))
    last_text = format_date(row.get('last_seen'), show_time=True)

    days_ago = "неизвестно"
    try:
        reg_dt = datetime.fromisoformat(row['registered_at'])
        days_ago = (datetime.now() - reg_dt).days
    except Exception:
        pass

    rel_line = "💔 Свободен(на)"
    rel_system = context.bot_data.get('relationship_system')
    if rel_system:
        rel = rel_system.db.get_relationship(target_user.id)
        if rel:
            rel_line = f"💞 Уровень {rel['level']} (партнёр: id {rel['partner_id']})"

    text = (
        f"📇 <b>КТО ЭТО:</b> {name} ({uname_link})\n\n"
        f"🆔 ID: <code>{target_user.id}</code>\n"
        f"📅 Зарегистрирован(а): {reg_text} ({days_ago} дн. назад)\n"
        f"🕐 Последний раз был(а): {last_text}\n\n"
        f"⚡ <b>АКТИВНОСТЬ</b> (действий в боте):\n"
        f"• За час: {counts['час']}\n"
        f"• За день: {counts['день']}\n"
        f"• За неделю: {counts['неделя']}\n"
        f"• За месяц: {counts['месяц']}\n"
        f"• За год: {counts['год']}\n"
        f"• За всё время: {counts['всё время']}\n\n"
        f"{rel_line}"
    )
    return text


async def whoi_command(update: Update, context) -> None:
    user = update.effective_user
    db = UserDatabase()
    row = db.get_user_by_id(user.id)
    if not row:
        await update.message.reply_text(
            "❌ Ты ещё не зарегистрирован в системе.\n"
            "Напиши /activate, чтобы начать!"
        )
        return
    counts = count_activity(db, user.id)
    text = build_report(user, row, counts, context)
    await update.message.reply_text(
        text,
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )


async def whoyou_command(update: Update, context) -> None:
    target_user = None
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    elif context.args and context.args[0].startswith('@'):
        uname = context.args[0][1:].lower()
        db = UserDatabase()
        row = db.get_user_by_username(uname)
        if row:
            class FakeUser:
                id = row['user_id']
                username = row['username']
                first_name = row['first_name']
                last_name = row.get('last_name') or ''
            target_user = FakeUser()
    if not target_user:
        await update.message.reply_text(
            "❌ Не понимаю, кого смотреть.\n"
            "Ответь на сообщение человека или напиши: /whoyou @username"
        )
        return
    db = UserDatabase()
    row = db.get_user_by_id(target_user.id)
    if not row:
        await update.message.reply_text(
            "❌ Этот пользователь ещё не зарегистрирован.\n"
            "Пусть напишет /activate"
        )
        return
    counts = count_activity(db, target_user.id)
    text = build_report(target_user, row, counts, context)
    await update.message.reply_text(
        text,
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )

import logging
from telegram import Update, LinkPreviewOptions
from datetime import datetime
from telegram import Update
from telegram.constants import ParseMode
from database import UserDatabase
from utils import escape_markdown_v2, format_user_link, format_time_ago
from state import BOT_USERNAME

logger = logging.getLogger(__name__)

async def start_command(update: Update, context) -> None:
    user = update.effective_user
    safe_name = escape_markdown_v2(user.first_name)
    welcome_text = (
        f"👋 Привет, {safe_name}\\!\n"
        f"🤖 <em>Я бот для милых RP\\-взаимодействий</em>\n"
        f"🎯 <em>КАК ИСПОЛЬЗОВАТЬ:</em>\n"
        f"1\\. В ЛС с ботом:\n"
        f"   `обнять @username`\n"
        f"   `начать отношения @username`\n"
        f"2\\. В ЛС с другом:\n"
        f"   `@{BOT_USERNAME} обнять @username`\n"
        f"3\\. В группах:\n"
        f"   `/hug @username`\n"
        f"✨ <em>РАБОТАЕТ ВЕЗДЕ\\!</em>"
    )
    await update.message.reply_text(welcome_text, parse_mode=ParseMode.MARKDOWN_V2)

async def help_command(update: Update, context) -> None:
    from commands_data import COMMANDS
    help_text = (
        "📚 *ИНСТРУКЦИЯ:*\n"
        "🎯 *СПОСОБ 1 (в ЛС с ботом):*\n"
        "Напишите мне напрямую:\n"
        "`обнять @username`\n"
        "`начать отношения @username`\n"
        "`мои отношения`\n"
        "`завершить отношения`\n"
        "🎯 *СПОСОБ 2 (в ЛС с другом):*\n"
        f"Начните писать: `@{BOT_USERNAME} обнять`\n"
        "Выберите команду из списка\n"
        "🎯 *СПОСОБ 3 (в группах):*\n"
        "`/hug @username`\n\n"
        "📋 *ВСЕ КОМАНДЫ:*\n"
    )
    for cmd_name, cmd_data in COMMANDS.items():
        safe_cmd = escape_markdown_v2(cmd_name)
        safe_latin = escape_markdown_v2(cmd_data['latin'])
        help_text += f"{cmd_data['emoji']} `{safe_cmd}` (/{safe_latin})\n"
    await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN_V2)

async def activate_me(update: Update, context):
    user = update.effective_user
    if not user.username:
        await update.message.reply_text(
            "❌ У тебя нет username!\n"
            "Установи его в настройках Telegram и попробуй снова."
        )
        return
    username = user.username.lower()
    user_id = user.id
    first_name = user.first_name
    last_name = user.last_name or ""
    db = UserDatabase()
    if db.register_user(user_id, username, first_name, last_name):
        user_cache = context.bot_data.get('user_cache', {})
        user_cache[username] = user_id
        context.bot_data['user_cache'] = user_cache
        await update.message.reply_text(
            f"✅ *Ты успешно зарегистрирован в системе!*\n"
            f"👤 *Username:* @{username}\n"
            f"🆔 *ID:* `{user_id}`\n"
            f"📝 *Имя:* {first_name}\n"
            f"✨ *Что дальше?*\n"
            f"• Используй `начать отношения @username`\n"
            f"• Используй `/my_rels` чтобы посмотреть свои отношения",
            parse_mode=ParseMode.MARKDOWN
        )
        db.log_activity(user_id, username, "registration", update.effective_chat.id)
    else:
        await update.message.reply_text("❌ *Ошибка регистрации*\nПопробуй позже.", parse_mode=ParseMode.MARKDOWN)

async def find_user_iris(update: Update, context):
    if not context.args or not context.args[0].startswith('@'):
        await update.message.reply_text("❌ Используй: /finduser @username")
        return
    username = context.args[0][1:].lower()
    try:
        db = UserDatabase()
        user_data = db.get_user_by_username(username)
        if user_data:
            user_id = user_data['user_id']
            first_name = user_data['first_name']
            last_seen = user_data['last_seen'][:10] if user_data['last_seen'] else "неизвестно"
            await update.message.reply_text(
                f"✅ *Пользователь найден:*\n"
                f"👤 *Username:* @{username}\n"
                f"🆔 *ID:* `{user_id}`\n"
                f"📝 *Имя:* {first_name}\n"
                f"🕐 *Последняя активность:* {last_seen}",
                parse_mode=ParseMode.MARKDOWN
            )
        else:
            await update.message.reply_text(f"❌ Пользователь @{username} не найден в базе.\nПопроси его написать /activate")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

async def find_user_direct(update: Update, context):
    if not context.args or not context.args[0].startswith('@'):
        await update.message.reply_text("❌ Укажите пользователя: /finddirect @username")
        return
    username = context.args[0][1:]
    try:
        chat = await context.bot.get_chat(f"@{username}")
        user_cache = context.bot_data.get('user_cache', {})
        user_cache[username.lower()] = chat.id
        context.bot_data['user_cache'] = user_cache
        await update.message.reply_text(
            f"✅ *Пользователь @{username} найден!*\n"
            f"🆔 *ID:* `{chat.id}`\n"
            f"📝 *Имя:* {chat.first_name}\n"
            f"💾 *Сохранен в кеш*",
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Пользователь @{username} не найден: {e}")

async def get_my_id(update: Update, context):
    user = update.effective_user
    await update.message.reply_text(
        f"👤 <em>Ваш ID:</em> `{user.id}`\n"
        f"👤 <em>Username:</em> @{user.username}\n"
        f"👤 <em>First name:</em> {user.first_name}",
        parse_mode=ParseMode.MARKDOWN
    )

async def show_cache(update: Update, context):
    user_cache = context.bot_data.get('user_cache', {})
    if user_cache:
        text = "📚 <em>Кеш пользователей:</em>\n"
        for username, user_id in list(user_cache.items())[:20]:
            text += f"• @{username}: `{user_id}`\n"
        await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text("📭 Кеш пуст")

async def update_user_cache(update: Update, context):
    if not update.message or not update.effective_user or not update.effective_user.username:
        return
    username = update.effective_user.username.lower()
    user_id = update.effective_user.id
    user_cache = context.bot_data.get('user_cache', {})
    user_cache[username] = user_id
    context.bot_data['user_cache'] = user_cache
    try:
        db = UserDatabase()
        if not db.get_user_by_id(user_id):
            db.register_user(user_id, username, update.effective_user.first_name, update.effective_user.last_name or "")
        db.update_last_seen(user_id)
        chat_id = update.effective_chat.id if update.effective_chat else None
        db.log_activity(user_id, username, "message", chat_id)
    except Exception as e:
        logger.warning(f"⚠️ Ошибка обновления БД: {e}")


async def list_users(update: Update, context):
    db = UserDatabase()
    users = db.get_all_users()
    if not users:
        await update.message.reply_text("📭 В базе пока нет зарегистрированных пользователей")
        return

    text = "📋 <b>Зарегистрированные пользователи:</b>\n\n"
    for username, user_id, first_name, registered_at in users[:20]:
        date = registered_at[:10] if registered_at else "неизвестно"
        safe_name = first_name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

        if username:
            safe_uname = username.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            user_link = f'<a href="https://t.me/{safe_uname}">{safe_name}</a>'
        else:
            user_link = f'<a href="tg://user?id={user_id}">{safe_name}</a>'

        text += f"• {user_link} — <code>{user_id}</code>\n"
        text += f"  📅 Зарегистрирован: {date}\n\n"

    if len(users) > 20:
        text += f"\n... и еще {len(users) - 20} пользователей"

    await update.message.reply_text(text, parse_mode=ParseMode.HTML)

async def user_stats(update: Update, context):
    user = update.effective_user
    db = UserDatabase()
    user_data = db.get_user_by_id(user.id)
    if not user_data:
        await update.message.reply_text("❌ Ты еще не зарегистрирован!\nИспользуй /activate чтобы зарегистрироваться.")
        return
    username = user_data['username']
    registered = user_data['registered_at'][:16] if user_data['registered_at'] else "неизвестно"
    last_seen = user_data['last_seen'][:16] if user_data['last_seen'] else "неизвестно"
    await update.message.reply_text(
        f"📊 *Твоя статистика:*\n"
        f"👤 Username: @{username}\n"
        f"🆔 ID: `{user.id}`\n"
        f"📝 Имя: {user_data['first_name']}\n"
        f"📅 Зарегистрирован: {registered}\n"
        f"🕐 Последняя активность: {last_seen}",
        parse_mode=ParseMode.MARKDOWN
    )


def _build_top_text(users_list, period_name):
    if not users_list:
        return f"🏆 <b>Топ активности за {period_name}:</b>\n\nПока нет данных 😔"

    text = f"🏆 <b>Топ активности за {period_name}:</b>\n\n"

    for i, user in enumerate(users_list, 1):

        user_id = user.get('user_id')
        username = user.get('username')
        first_name = user.get('first_name', 'неизвестно')
        actions = user.get('action_count', 0)

        safe_name = first_name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

        if username:
            safe_uname = username.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            user_link = f'<a href="https://t.me/{safe_uname}">{safe_name}</a>'
        else:
            user_link = f'<a href="tg://user?id={user_id}">{safe_name}</a>'

        if i == 1:
            medal = "🥇"
        elif i == 2:
            medal = "🥈"
        elif i == 3:
            medal = "🥉"
        else:
            medal = f"{i}."

        text += f"{medal} {user_link} — {actions} соо\n"

    return text



async def top_day(update: Update, context):
    if update.effective_chat.type not in ('group', 'supergroup'):
        await update.message.reply_text("❌ Эта команда работает только в группах!")
        return
    db = UserDatabase()
    chat_id = update.effective_chat.id
    users = db.get_top_active_users(chat_id=chat_id, period_days=1, limit=50)
    await update.message.reply_text(
        _build_top_text(users, "день"),
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )

async def top_week(update: Update, context):
    if update.effective_chat.type not in ('group', 'supergroup'):
        await update.message.reply_text("❌ Эта команда работает только в группах!")
        return
    db = UserDatabase()
    chat_id = update.effective_chat.id
    users = db.get_top_active_users(chat_id=chat_id, period_days=7, limit=50)
    await update.message.reply_text(
        _build_top_text(users, "неделю"),
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )


async def top_month(update: Update, context):
    if update.effective_chat.type not in ('group', 'supergroup'):
        await update.message.reply_text("❌ Эта команда работает только в группах!")
        return
    db = UserDatabase()
    chat_id = update.effective_chat.id
    users = db.get_top_active_users(chat_id=chat_id, period_days=30, limit=50)
    await update.message.reply_text(
        _build_top_text(users, "месяц"),
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )


async def top_year(update: Update, context):
    if update.effective_chat.type not in ('group', 'supergroup'):
        await update.message.reply_text("❌ Эта команда работает только в группах!")
        return
    db = UserDatabase()
    chat_id = update.effective_chat.id
    users = db.get_top_active_users(chat_id=chat_id, period_days=365, limit=50)
    await update.message.reply_text(
        _build_top_text(users, "год"),
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )


async def top_all(update: Update, context):
    if update.effective_chat.type not in ('group', 'supergroup'):
        await update.message.reply_text("❌ Эта команда работает только в группах!")
        return
    db = UserDatabase()
    chat_id = update.effective_chat.id
    users = db.get_top_active_users(chat_id=chat_id, period_days=None, limit=50)
    await update.message.reply_text(
        _build_top_text(users, "всё время"),
        parse_mode=ParseMode.HTML,
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )

async def inactive_list(update: Update, context):
    if update.effective_chat.type not in ('group', 'supergroup'):
        await update.message.reply_text("❌ Эта команда работает только в группах!")
        return

    days_threshold = 1
    if context.args and context.args[0].isdigit():
        days_threshold = int(context.args[0])

    db = UserDatabase()
    inactive = db.get_inactive_users(chat_id=update.effective_chat.id, days=days_threshold)

    if not inactive:
        if days_threshold == 1:
            day_word = "1 день"
        elif 2 <= days_threshold <= 4:
            day_word = f"{days_threshold} дня"
        else:
            day_word = f"{days_threshold} дней"
        await update.message.reply_text(
            f"✖️ Неактив чата дольше, чем {day_word}:\n\n"
            f"Все участники активны! 🎉",
            parse_mode=ParseMode.HTML
        )
        return

    active_in_chat = []
    for user in inactive:
        try:
            chat_member = await context.bot.get_chat_member(
                update.effective_chat.id, user['user_id']
            )
            if chat_member.status in ('member', 'administrator', 'creator'):
                active_in_chat.append(user)
        except Exception:
            pass

    if not active_in_chat:
        if days_threshold == 1:
            day_word = "1 день"
        elif 2 <= days_threshold <= 4:
            day_word = f"{days_threshold} дня"
        else:
            day_word = f"{days_threshold} дней"
        await update.message.reply_text(
            f"✖️ Неактив чата дольше, чем {day_word}:\n\n"
            f"Все неактивные уже покинули чат! 🎉",
            parse_mode=ParseMode.HTML
        )
        return

    if days_threshold == 1:
        day_word = "1 день"
    elif 2 <= days_threshold <= 4:
        day_word = f"{days_threshold} дня"
    else:
        day_word = f"{days_threshold} дней"

    text = f"✖️ Неактив чата дольше, чем {day_word}:\n\n"

    for i, user in enumerate(active_in_chat[:50], 1):
        user_id = user.get('user_id')
        username = user.get('username')
        first_name = user.get('first_name', 'Пользователь')
        days = user.get('days_inactive', 0)

        safe_name = first_name.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        if username:
            safe_uname = username.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            user_link = f'<a href="https://t.me/{safe_uname}">{safe_name}</a>'
        else:
            user_link = f'<a href="tg://user?id={user_id}">{safe_name}</a>'

        if days >= 30:
            emoji = "💀"
        elif days >= 14:
            emoji = "😴"
        elif days >= 7:
            emoji = "😪"
        else:
            emoji = "😐"

        time_ago = format_time_ago(user.get('last_seen'))
        text += f"{i}. {emoji} {user_link} ({time_ago})\n"

    if len(active_in_chat) > 50:
        text += f"\n... и ещё {len(active_in_chat) - 50} участников"

    text += f"\n\n🗓 Всего неактивных: {len(active_in_chat)}"
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)

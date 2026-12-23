import re
import logging
import random
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InlineQueryResultArticle, InputTextMessageContent
from telegram.constants import ParseMode

from state import BOT_USERNAME, active_requests
from utils import generate_request_id, escape_markdown_v2
from commands_data import COMMANDS

logger = logging.getLogger(__name__)



async def handle_private_message(update: Update, context) -> None:
    if update.effective_chat.type != 'private':
        return

    text = (update.message.text or '').strip().lower()
    if not text:
        return

    rel_system = context.bot_data.get('relationship_system')

    if rel_system:

        rel_start_pattern = rf'^(начать отношения|отношения|createpair)\s+(@\w+)$'
        rel_start_match = re.search(rel_start_pattern, text, re.IGNORECASE)
        if rel_start_match:
            context.args = [rel_start_match.group(2)]
            await rel_system.start_relationship(update, context)
            return

        if text in ('мои отношения', 'my_rels', 'my rels'):
            await rel_system.my_relationships(update, context)
            return

        if text in ('завершить отношения', 'end_rel', 'end rel', 'закончить отношения', 'расстаться'):
            await rel_system.end_relationship_all(update, context)
            return

        if text in ('предложение', 'propose', 'помолвка', 'сделать предложение'):
            await rel_system.propose(update, context)
            return

        if text in ('брак', 'marry', 'пожениться', 'свадьба'):
            await rel_system.marry(update, context)
            return

        if text in ('развод', 'divorce', 'развестись'):
            await rel_system.divorce(update, context)
            return

        if text in ('статистика', 'relstats', 'rel stats', 'статистика отношений'):
            await rel_system.rel_stats(update, context)
            return

        if text in ('свидание', 'date'):
            await rel_system.date_command(update, context)
            return
        if text in ('кино', 'movie', 'сходить в кино'):
            await rel_system.movie_command(update, context)
            return
        if text in ('ресторан', 'restaurant', 'сходить в ресторан'):
            await rel_system.restaurant_command(update, context)
            return
        if text in ('отпуск', 'vacation', 'поехать в отпуск'):
            await rel_system.vacation_command(update, context)
            return

        if text in ('пол', 'setgender', 'set gender', 'сменить пол', 'изменить пол'):
            await rel_system.set_gender(update, context)
            return

        if text in ('роль', 'setrole', 'set role', 'сменить роль', 'изменить роль'):
            await rel_system.set_role(update, context)
            return


        rel_with_user = re.search(
            rf'^(помолвка|предложение|брак|пожениться|свадьба|свидание|кино|ресторан|отпуск)\s+(@\w+)$',
            text, re.IGNORECASE
        )
        if rel_with_user:
            cmd = rel_with_user.group(1)
            target_mention = rel_with_user.group(2)
            context.args = [target_mention]
            if cmd in ('помолвка', 'предложение'):
                await rel_system.propose(update, context)
            elif cmd in ('брак', 'пожениться', 'свадьба'):
                await rel_system.marry(update, context)
            elif cmd == 'свидание':
                await rel_system.special_action(update, context, 'date')
            elif cmd == 'кино':
                await rel_system.special_action(update, context, 'movie')
            elif cmd == 'ресторан':
                await rel_system.special_action(update, context, 'restaurant')
            elif cmd == 'отпуск':
                await rel_system.special_action(update, context, 'vacation')
            return


    pattern = rf'^({"|".join(re.escape(k) for k in COMMANDS.keys())})\s+(@\w+)$'
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return

    command = match.group(1).lower()
    target_mention = match.group(2)

    if command not in COMMANDS:
        return

    user = update.effective_user
    request_id = generate_request_id()

    active_requests[request_id] = {
        'from_user_id': user.id,
        'from_name': user.first_name,
        'from_username': user.username,
        'target_mention': target_mention,
        'target_username': target_mention.replace('@', '').lower(),
        'command': command,
        'chat_id': update.effective_chat.id,
        'timestamp': datetime.now(),
        'mode': 'private'
    }

    keyboard = [[
        InlineKeyboardButton("✅ Да, согласен(а)", callback_data=f"yes_{request_id}"),
        InlineKeyboardButton("❌ Нет, отказываюсь", callback_data=f"no_{request_id}")
    ]]

    from_display = f"@{user.username}" if user.username else user.first_name

    await update.message.reply_text(
        f"📨 ЗАПРОС НА ВЗАИМОДЕЙСТВИЕ\n"
        f"👤 От: {from_display}\n"
        f"🎯 Кому: {target_mention}\n"
        f"✨ Действие: {command}\n"
        f"{target_mention}, вы согласны на это действие?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )



async def handle_message(update: Update, context) -> None:
    user = update.effective_user
    text = update.message.text or ''
    rel_system = context.bot_data.get('relationship_system')

    if f"@{BOT_USERNAME}" not in text.lower():
        return


    if rel_system:
        auto_rel = re.search(
            rf'@{BOT_USERNAME}\s+(мои отношения|расстаться|завершить отношения|закончить отношения|развестись|развод|роль|пол)$',
            text, re.IGNORECASE
        )
        if auto_rel:
            cmd = auto_rel.group(1).lower()
            if cmd in ('мои отношения',):
                await rel_system.my_relationships(update, context)
            elif cmd in ('расстаться', 'завершить отношения', 'закончить отношения'):
                rel = rel_system.db.get_relationship(user.id)
                if not rel:
                    await update.message.reply_text("❌ У вас нет активных отношений.")
                else:
                    partner_name = await rel_system._get_username_by_id(rel['partner_id'])
                    rel_system.db.end_relationship(user.id)
                    await update.message.reply_text(
                        f"💔 {user.first_name} завершил(а) отношения с {partner_name}.\n"
                        f"Вы можете восстановить их позже."
                    )
            elif cmd in ('развестись', 'развод'):
                await rel_system.divorce(update, context)
            elif cmd == 'роль':
                await rel_system.set_role(update, context)
            elif cmd == 'пол':
                await rel_system.set_gender(update, context)
            return


    rel_start = re.search(rf'@{BOT_USERNAME}\s+(начать отношения|отношения)\s+(@\w+)', text, re.IGNORECASE)
    if rel_start:
        target_mention = rel_start.group(2)
        if rel_system:
            context.args = [target_mention]
            await rel_system.start_relationship(update, context)
        return


    rel_propose = re.search(rf'@{BOT_USERNAME}\s+(помолвка|предложение|propose)\s+(@\w+)', text, re.IGNORECASE)
    if rel_propose:
        if rel_system:
            await rel_system.propose(update, context)
        return


    rel_marry = re.search(rf'@{BOT_USERNAME}\s+(брак|пожениться|свадьба|marry)\s+(@\w+)', text, re.IGNORECASE)
    if rel_marry:
        if rel_system:
            await rel_system.marry(update, context)
        return


    special_map = {
        'свидание': 'date', 'date': 'date',
        'кино': 'movie', 'movie': 'movie',
        'ресторан': 'restaurant', 'restaurant': 'restaurant',
        'отпуск': 'vacation', 'vacation': 'vacation',
    }
    special_match = re.search(
        rf'@{BOT_USERNAME}\s+(свидание|кино|ресторан|отпуск|date|movie|restaurant|vacation)\s+(@\w+)',
        text, re.IGNORECASE
    )
    if special_match:
        action_name = special_match.group(1).lower()
        target_mention = special_match.group(2)
        action_type = special_map.get(action_name)

        if not action_type or not rel_system:
            return

        rel = rel_system.db.get_relationship(user.id)
        if not rel:
            await update.message.reply_text("❌ У вас нет отношений. Создайте: начать отношения @username")
            return

        cooldown = rel_system.db.check_special_cooldown(user.id, rel['partner_id'], action_type)
        if cooldown:
            hours = int(cooldown.total_seconds() // 3600)
            minutes = int((cooldown.total_seconds() % 3600) // 60)
            await update.message.reply_text(f"⏰ Кулдаун! Подождите ещё {hours}ч {minutes}мин.")
            return

        request_id = generate_request_id()
        action_data = {
            'date': {'name': 'Свидание', 'emoji': '💑', 'energy': 10},
            'movie': {'name': 'Сходить в кино', 'emoji': '🎬', 'energy': 15},
            'restaurant': {'name': 'Сходить в ресторан', 'emoji': '🍽️', 'energy': 20},
            'vacation': {'name': 'Поехать в отпуск', 'emoji': '✈️', 'energy': 30},
        }
        action_info = action_data.get(action_type, {})

        active_requests[request_id] = {
            'from_user_id': user.id,
            'from_name': user.first_name,
            'from_username': user.username,
            'target_mention': target_mention,
            'target_username': target_mention.replace('@', '').lower(),
            'command': action_info.get('name', action_type),
            'chat_id': update.effective_chat.id,
            'timestamp': datetime.now(),
            'type': 'special',
            'action_type': action_type,
            'mode': 'rel'
        }

        keyboard = [[
            InlineKeyboardButton("✅ Да, согласен(а)", callback_data=f"special_yes_{request_id}"),
            InlineKeyboardButton("❌ Нет, отказываюсь", callback_data=f"special_no_{request_id}")
        ]]

        from_display = f"@{user.username}" if user.username else user.first_name

        await update.message.reply_text(
            f"{action_info.get('emoji', '✨')} *ЗАПРОС НА ОСОБОЕ ДЕЙСТВИЕ*\n"
            f"👤 *От:* {from_display}\n"
            f"🎯 *Кому:* {target_mention}\n"
            f"✨ *Действие:* {action_info.get('name', action_type)}\n"
            f"{target_mention}, вы согласны?",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return


    pattern = rf'@{BOT_USERNAME}\s+({"|".join(re.escape(k) for k in COMMANDS.keys())})\s+(@\w+)'
    match = re.search(pattern, text, re.IGNORECASE)

    if not match:
        if f"@{BOT_USERNAME}" in text:
            await update.message.reply_text(
                f"❌ Неверный формат!\n"
                f"✅ Правильно: @{BOT_USERNAME} команда @username\n"
                f"💡 Пример: @{BOT_USERNAME} обнять @anna"
            )
        return

    command = match.group(1).lower()
    target_mention = match.group(2)

    if command not in COMMANDS:
        await update.message.reply_text(f"❌ Неизвестная команда: {command}")
        return


    command_data = COMMANDS[command]
    command_type = command_data.get('type', 'rp')

    if command_type == 'relationship':
        if not rel_system:
            await update.message.reply_text("❌ Система отношений недоступна.")
            return
        context.args = [target_mention]
        if command == 'начать отношения':
            await rel_system.start_relationship(update, context)
        elif command == 'помолвка':
            await rel_system.propose(update, context)
        elif command == 'брак':
            await rel_system.marry(update, context)
        elif command == 'свидание':
            await rel_system.special_action(update, context, 'date')
        elif command == 'кино':
            await rel_system.special_action(update, context, 'movie')
        elif command == 'ресторан':
            await rel_system.special_action(update, context, 'restaurant')
        elif command == 'отпуск':
            await rel_system.special_action(update, context, 'vacation')
        return

    if command_type == 'relationship_auto':
        if not rel_system:
            await update.message.reply_text("❌ Система отношений недоступна.")
            return
        if command == 'мои отношения':
            await rel_system.my_relationships(update, context)
        elif command == 'расстаться':
            await rel_system.end_relationship_all(update, context)
        elif command == 'развестись':
            await rel_system.divorce(update, context)
        elif command == 'роль':
            await rel_system.set_role(update, context)
        elif command == 'пол':
            await rel_system.set_gender(update, context)
        return

    user_mention = f"@{user.username}" if user.username else user.first_name
    if target_mention.lower() == user_mention.lower():
        await update.message.reply_text("❌ Нельзя отправлять запрос самому себе!")
        return

    request_id = generate_request_id()
    active_requests[request_id] = {
        'from_user_id': user.id,
        'from_name': user.first_name,
        'from_username': user.username,
        'target_mention': target_mention,
        'target_username': target_mention.replace('@', '').lower(),
        'command': command,
        'chat_id': update.effective_chat.id,
        'message_id': None,
        'timestamp': datetime.now(),
        'mode': 'group'
    }

    keyboard = [[
        InlineKeyboardButton("✅ Да, согласен(а)", callback_data=f"yes_{request_id}"),
        InlineKeyboardButton("❌ Нет, отказываюсь", callback_data=f"no_{request_id}")
    ]]

    from_display = f"@{user.username}" if user.username else user.first_name

    try:
        message = await update.message.reply_text(
            f"📨 ЗАПРОС НА ВЗАИМОДЕЙСТВИЕ\n"
            f"👤 От: {from_display}\n"
            f"🎯 Кому: {target_mention}\n"
            f"✨ Действие: {command}\n"
            f"{target_mention}, вы согласны на это действие?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        active_requests[request_id]['message_id'] = message.message_id
    except Exception as e:
        logger.error(f"Ошибка отправки запроса: {e}")
        await update.message.reply_text("❌ Ошибка при создании запроса")



async def inline_query(update: Update, context) -> None:
    query_text = update.inline_query.query.strip()
    user = update.inline_query.from_user
    results = []

    if not query_text:
        count = 0
        for cmd_name, cmd_data in COMMANDS.items():
            if count >= 50:
                break
            if cmd_data.get('type') == 'relationship_auto':
                continue
            results.append(
                InlineQueryResultArticle(
                    id=f"template_{cmd_name}",
                    title=f"{cmd_data['emoji']} {cmd_name} @username",
                    description=f"Отправит запрос на {cmd_name}",
                    input_message_content=InputTextMessageContent(
                        message_text=f"@{BOT_USERNAME} {cmd_name} @username",
                        parse_mode=None
                    )
                )
            )
            count += 1
    else:
        pattern = rf'({"|".join(COMMANDS.keys())})\s+(@\w+)'
        match = re.search(pattern, query_text, re.IGNORECASE)

        if match:
            command = match.group(1).lower()
            target_mention = match.group(2)

            if command in COMMANDS:
                request_id = generate_request_id()
                active_requests[request_id] = {
                    'from_user_id': user.id,
                    'from_name': user.first_name,
                    'from_username': user.username,
                    'target_mention': target_mention,
                    'target_username': target_mention.replace('@', '').lower(),
                    'command': command,
                    'timestamp': datetime.now(),
                    'type': 'inline'
                }

                results.append(
                    InlineQueryResultArticle(
                        id=f"request_{request_id}",
                        title=f"{COMMANDS[command]['emoji']} {command} {target_mention}",
                        description=f"Отправить запрос на {command}",
                        input_message_content=InputTextMessageContent(
                            message_text=f"✨ {user.first_name} хочет {command} {target_mention}!",
                            parse_mode=None
                        ),
                        reply_markup=InlineKeyboardMarkup([[
                            InlineKeyboardButton(
                                "📨 Отправить запрос",
                                callback_data=f"send_{request_id}"
                            )
                        ]])
                    )
                )
        else:
            for cmd_name, cmd_data in COMMANDS.items():
                if (query_text.lower() in cmd_name.lower() or
                    cmd_name.lower().startswith(query_text.lower())):
                    results.append(
                        InlineQueryResultArticle(
                            id=f"cmd_{cmd_name}",
                            title=f"{cmd_data['emoji']} {cmd_name} @username",
                            description=f"Введите: {cmd_name} @username",
                            input_message_content=InputTextMessageContent(
                                message_text=f"@{BOT_USERNAME} {cmd_name} @username",
                                parse_mode=None
                            )
                        )
                    )

    if not results:
        count = 0
        for cmd_name, cmd_data in COMMANDS.items():
            if count >= 50:
                break
            if cmd_data.get('type') == 'relationship_auto':
                continue
            results.append(
                InlineQueryResultArticle(
                    id=f"fallback_{cmd_name}",
                    title=f"{cmd_data['emoji']} {cmd_name}",
                    description=f"Команда: {cmd_name}",
                    input_message_content=InputTextMessageContent(
                        message_text=f"@{BOT_USERNAME} {cmd_name} @username",
                        parse_mode=None
                    )
                )
            )
            count += 1

    await update.inline_query.answer(results, cache_time=1, is_personal=True)
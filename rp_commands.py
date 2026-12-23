import random
from relationship_system import MAX_ENERGY, RELATIONSHIP_LEVELS, START_ENERGY, SPECIAL_ACTIONS
import logging
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode

from state import active_requests, BOT_USERNAME
from utils import generate_request_id, escape_markdown_v2
from commands_data import COMMANDS
from relationship_system import MAX_ENERGY, RELATIONSHIP_LEVELS, START_ENERGY

logger = logging.getLogger(__name__)


async def process_group_command(update: Update, context, command: str):

    try:
        mode = 'private' if update.effective_chat.type == 'private' else 'group'
        await _process_rp_command(update, context, command, mode=mode)
    except Exception as e:
        logger.exception(f"Ошибка RP-команды {command}")
        try:
            await update.message.reply_text(f"⚠️ Ошибка при обработке RP-команды: {e}")
        except Exception:
            pass


async def process_relationship_command(update: Update, context, command: str):

    rel_system = context.bot_data.get('relationship_system')
    user = update.effective_user

    if not rel_system:
        await update.message.reply_text("❌ Система отношений недоступна.")
        return

    if not context.args or not context.args[0].startswith('@'):
        latin = COMMANDS.get(command, {}).get('latin', 'command')
        await update.message.reply_text(f"❌ Укажите партнёра: /rel_{latin} @username")
        return

    target_mention = context.args[0]

    rel = rel_system.db.get_relationship(user.id)
    if not rel:
        await update.message.reply_text(
            "❌ У вас нет активных отношений.\n"
            "Создайте их: /createpair @username"
        )
        return

    target_id = await rel_system._get_user_id_by_mention(target_mention)
    if not target_id:
        await update.message.reply_text(
            "❌ Партнёр не найден.\n"
            "Пусть он напишет /activate, или попробуй /finddirect @username"
        )
        return

    if target_id != rel['partner_id']:
        await update.message.reply_text(
            "❌ Команды отношений можно использовать только со своим партнёром."
        )
        return

    can_use, error_msg = rel_system.check_command_available(user.id, command, target_id)
    if not can_use:
        await update.message.reply_text(error_msg, parse_mode=ParseMode.MARKDOWN)
        return

    await _process_rp_command(update, context, command, mode='rel')

async def hug_command(update: Update, context) -> None:
    """Команда /hug @username"""
    await process_group_command(update, context, 'обнять')

async def kiss_command(update: Update, context) -> None:
    """Команда /kiss @username"""
    await process_group_command(update, context, 'поцеловать')

async def pet_command(update: Update, context) -> None:
    """Команда /pet @username"""
    await process_group_command(update, context, 'погладить')

async def lick_command(update: Update, context) -> None:
    """Команда /lick @username"""
    await process_group_command(update, context, 'лизать')

async def bite_command(update: Update, context) -> None:
    """Команда /bite @username"""
    await process_group_command(update, context, 'кусь')

async def tea_command(update: Update, context) -> None:
    """Команда /tea @username"""
    await process_group_command(update, context, 'пригласить на чай')

async def cuddle_command(update: Update, context) -> None:
    """Команда /cuddle @username"""
    await process_group_command(update, context, 'потискать')

async def sleep_command(update: Update, context) -> None:
    """Команда /sleep @username"""
    await process_group_command(update, context, 'уложить спать')

async def lay_command(update: Update, context) -> None:
    """Команда /lay @username"""
    await process_group_command(update, context, 'лечь рядом')

async def treat_command(update: Update, context) -> None:
    """Команда /treat @username"""
    await process_group_command(update, context, 'дать вкусняшку')

async def five_command(update: Update, context) -> None:
    """Команда /five @username"""
    await process_group_command(update, context, 'дать пять')

async def blanket_command(update: Update, context) -> None:
    """Команда /blanket @username"""
    await process_group_command(update, context, 'укрыть')

async def feed_command(update: Update, context) -> None:
    """Команда /feed @username"""
    await process_group_command(update, context, 'покормить')

async def wink_command(update: Update, context) -> None:
    """Команда /wink @username"""
    await process_group_command(update, context, 'подмигнуть')

async def smile_command(update: Update, context) -> None:
    """Команда /smile @username"""
    await process_group_command(update, context, 'улыбнуться')

async def tickle_command(update: Update, context) -> None:
    """Команда /tickle @username"""
    await process_group_command(update, context, 'пощекотать')

async def spank_command(update: Update, context) -> None:
    """Команда /spank @username"""
    await process_group_command(update, context, 'шлёпнуть')

async def scratch_command(update: Update, context) -> None:
    """Команда /scratch @username"""
    await process_group_command(update, context, 'почесать за ушком')

async def bonk_command(update: Update, context) -> None:
    """Команда /bonk @username"""
    await process_group_command(update, context, 'стукнуть')

async def hit_command(update: Update, context) -> None:
    """Команда /hit @username"""
    await process_group_command(update, context, 'ударить')

async def bite2_command(update: Update, context) -> None:
    """Команда /bite2 @username"""
    await process_group_command(update, context, 'укусить')

async def hardbite_command(update: Update, context) -> None:
    """Команда /hardbite @username"""
    await process_group_command(update, context, 'сильно укусить')

async def splash_command(update: Update, context) -> None:
    """Команда /splash @username"""
    await process_group_command(update, context, 'поплескаться в воде')

async def bath_command(update: Update, context) -> None:
    """Команда /bath @username"""
    await process_group_command(update, context, 'искупать')

async def muff_command(update: Update, context) -> None:
    """Команда /muff @username"""
    await process_group_command(update, context, 'сделать куни')

async def fellate_command(update: Update, context) -> None:
    """Команда /fellate @username"""
    await process_group_command(update, context, 'сделать минет')

async def sex_command(update: Update, context) -> None:
    """Команда /sex @username"""
    await process_group_command(update, context, 'заняться сексом')

async def suckboobs_command(update: Update, context) -> None:
    """Команда /suckboobs @username"""
    await process_group_command(update, context, 'пососать грудь')

async def raise_command(update: Update, context) -> None:
    """Команда /raise @username"""
    await process_group_command(update, context, 'взять на ручки')

async def forehead_command(update: Update, context) -> None:
    """Команда /forehead @username"""
    await process_group_command(update, context, 'чмокнуть в лобик')

async def cheek_command(update: Update, context) -> None:
    """Команда /cheek @username"""
    await process_group_command(update, context, 'чмокнуть в щёчку')

async def belly_command(update: Update, context) -> None:
    """Команда /belly @username"""
    await process_group_command(update, context, 'почесать животик')

async def clothes_command(update: Update, context) -> None:
    """Команда /clothes @username"""
    await process_group_command(update, context, 'переодеть')

async def gift_command(update: Update, context) -> None:
    """Команда /gift @username"""
    await process_group_command(update, context, 'сделать подарок')

async def massage_command(update: Update, context) -> None:
    """Команда /massage @username"""
    await process_group_command(update, context, 'сделать массаж')

async def cook_command(update: Update, context) -> None:
    """Команда /cook @username"""
    await process_group_command(update, context, 'приготовить любимое блюдо')

async def makeup_command(update: Update, context) -> None:
    """Команда /makeup @username"""
    await process_group_command(update, context, 'накрасить')

async def picture_command(update: Update, context) -> None:
    """Команда /picture @username"""
    await process_group_command(update, context, 'нарисовать портрет')

async def licknose_command(update: Update, context) -> None:
    """Команда /licknose @username"""
    await process_group_command(update, context, 'облизнуть')

async def tie_command(update: Update, context) -> None:
    """Команда /tie @username"""
    await process_group_command(update, context, 'связать')

async def diaper_command(update: Update, context) -> None:
    """Команда /diaper @username"""
    await process_group_command(update, context, 'одеть подгузник')

async def anilingus_command(update: Update, context) -> None:
    """Команда /anilingus @username"""
    await process_group_command(update, context, 'сделать анилингус')

async def _process_rp_command(update: Update, context, command, mode: str = 'group'):
    if context.args and context.args[0].startswith('@'):
        target_mention = context.args[0]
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
            'mode': mode
        }

        keyboard = [[
            InlineKeyboardButton("✅ Да, согласен(а)", callback_data=f"yes_{request_id}"),
            InlineKeyboardButton("❌ Нет, отказываюсь", callback_data=f"no_{request_id}")
        ]]

        from_display = f"@{user.username}" if user.username else user.first_name
        safe_from = escape_markdown_v2(from_display)
        safe_target = escape_markdown_v2(target_mention)
        safe_command = escape_markdown_v2(command)

        try:
            message = await update.message.reply_text(
                f"📨 *ЗАПРОС НА ВЗАИМОДЕЙСТВИЕ*\n"
                f"👤 *От\\:* {safe_from}\n"
                f"🎯 *Кому\\:* {safe_target}\n"
                f"✨ *Действие\\:* {safe_command}\n"
                f"{safe_target}, вы согласны на это действие\\?",
                parse_mode=ParseMode.MARKDOWN_V2,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            active_requests[request_id]['message_id'] = message.message_id
        except Exception:
            message = await update.message.reply_text(
                f"📨 ЗАПРОС НА ВЗАИМОДЕЙСТВИЕ\n"
                f"👤 От: {from_display}\n"
                f"🎯 Кому: {target_mention}\n"
                f"✨ Действие: {command}\n"
                f"{target_mention}, вы согласны на это действие?",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            active_requests[request_id]['message_id'] = message.message_id
    else:
        latin_cmd = COMMANDS[command]['latin']
        safe_latin = escape_markdown_v2(latin_cmd)
        await update.message.reply_text(
            f"❌ Укажите пользователя\\: `/{safe_latin} @username`",
            parse_mode=ParseMode.MARKDOWN_V2
        )


async def button_handler(update: Update, context) -> None:
    query = update.callback_query
    user = query.from_user

    await query.answer()
    data = query.data
    logger.info(f"🔘 Нажата кнопка: '{data}' от @{user.username}")


    if data.startswith('send_'):
        request_id = data[5:]

        if request_id not in active_requests:
            await query.answer("❌ Запрос устарел или не найден", show_alert=True)
            return

        request = active_requests[request_id]

        if user.id != request['from_user_id']:
            await query.answer("❌ Только отправитель может отправить этот запрос!", show_alert=True)
            return

        keyboard = [[
            InlineKeyboardButton("✅ Да, согласен(а)", callback_data=f"yes_{request_id}"),
            InlineKeyboardButton("❌ Нет, отказываюсь", callback_data=f"no_{request_id}")
        ]]

        from_display = f"@{request['from_username']}" if request['from_username'] else request['from_name']

        try:
            safe_from = escape_markdown_v2(from_display)
            safe_target = escape_markdown_v2(request['target_mention'])
            safe_command = escape_markdown_v2(request['command'])

            await query.edit_message_text(
                f"📨 *ЗАПРОС НА ВЗАИМОДЕЙСТВИЕ*\n"
                f"👤 *От\\:* {safe_from}\n"
                f"🎯 *Кому\\:* {safe_target}\n"
                f"✨ *Действие\\:* {safe_command}\n"
                f"{safe_target}, вы согласны на это действие\\?",
                parse_mode=ParseMode.MARKDOWN_V2,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except Exception as e:
            logger.error(f"Markdown ошибка: {e}")
            await query.edit_message_text(
                f"📨 ЗАПРОС НА ВЗАИМОДЕЙСТВИЕ\n"
                f"👤 От: {from_display}\n"
                f"🎯 Кому: {request['target_mention']}\n"
                f"✨ Действие: {request['command']}\n"
                f"{request['target_mention']}, вы согласны на это действие?",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

        request['chat_id'] = query.message.chat.id
        request['message_id'] = query.message.message_id
        request['is_sent'] = True
        return


    if data.startswith('yes_'):
        request_id = data[4:]

        if request_id not in active_requests:
            await query.answer("❌ Запрос больше не актуален", show_alert=True)
            return

        request = active_requests[request_id]

        target_username = request['target_username']
        user_username = user.username.lower() if user.username else user.first_name.lower()

        if (user_username != target_username and
            user.first_name.lower() != target_username and
            (not user.username or f"@{user.username.lower()}" != request['target_mention'].lower())):
            await query.answer("❌ Этот запрос адресован не вам!", show_alert=True)
            return

        command_data = COMMANDS[request['command']]
        from_display = f"@{request['from_username']}" if request['from_username'] else request['from_name']
        user_display = f"@{user.username}" if user.username else user.first_name


        command_type = command_data.get('type', 'rp')
        rel_system = context.bot_data.get('relationship_system')

        if command_type == 'relationship' and rel_system:
            from_id = request['from_user_id']
            to_id = user.id

            if request['command'] == 'начать отношения':
                success = rel_system.db.create_relationship(from_id, to_id)
                if success:
                    rel = rel_system.db.get_relationship(from_id)
                    from_name = await rel_system._get_username_by_id(from_id)
                    to_name = await rel_system._get_username_by_id(to_id)
                    level_text = RELATIONSHIP_LEVELS.get(rel['level'], f"Уровень {rel['level']}")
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
                else:
                    await query.edit_message_text("❌ Ошибка при создании отношений.")

            elif request['command'] == 'помолвка':
                rel = rel_system.db.get_relationship(from_id)
                if rel and rel['level'] >= 6:
                    rel_system.db.set_level(from_id, to_id, 8)
                    await query.edit_message_text(
                        f"💍 *ПОМОЛВКА ПОДТВЕРЖДЕНА!*\n\n"
                        f"🎉 Ваш новый уровень: 💍 Помолвка",
                        parse_mode=ParseMode.MARKDOWN
                    )
                else:
                    await query.edit_message_text("❌ Для помолвки нужен уровень 6+.")

            elif request['command'] == 'брак':
                rel = rel_system.db.get_relationship(from_id)
                if rel and rel['level'] >= 8:
                    rel_system.db.set_level(from_id, to_id, 9)
                    await query.edit_message_text(
                        f"👰💒 *СВАДЬБА!* 💒🤵\n\n"
                        f"🎉 Поздравляем! Вы теперь в браке!",
                        parse_mode=ParseMode.MARKDOWN
                    )
                else:
                    await query.edit_message_text("❌ Для брака нужен уровень 8+.")

            elif request['command'] in ('свидание', 'кино', 'ресторан', 'отпуск'):
                action_map = {'свидание': 'date', 'кино': 'movie', 'ресторан': 'restaurant', 'отпуск': 'vacation'}
                action_type = action_map.get(request['command'])
                if action_type:
                    from relationship_system import SPECIAL_ACTIONS
                    action = SPECIAL_ACTIONS.get(action_type, {})
                    energy_gain = action.get('energy', 10)
                    success, new_energy = rel_system.db.add_energy(from_id, to_id, energy_gain)
                    if success:
                        rel_system.db.update_special_cooldown(from_id, to_id, action_type)
                        await query.edit_message_text(
                            f"{action.get('emoji', '✨')} *{action.get('name', 'Действие')}!*\n\n"
                            f"💖 +{energy_gain} энергии\n"
                            f"⚡ Текущая энергия: {new_energy}/{MAX_ENERGY}",
                            parse_mode=ParseMode.MARKDOWN
                        )
                    else:
                        await query.edit_message_text("❌ Ошибка при добавлении энергии.", reply_markup=InlineKeyboardMarkup([]))

            if request_id in active_requests:
                del active_requests[request_id]
            return

        mode = request.get('mode', 'group')
        rel_message = ""

        if mode == 'rel':
            rel_system = context.bot_data.get('relationship_system')
            if rel_system:
                can_use, error_msg = rel_system.check_command_available(
                    request['from_user_id'],
                    request['command'],
                    user.id
                )
                if not can_use:
                    await query.edit_message_text(error_msg, parse_mode=ParseMode.MARKDOWN)
                    if request_id in active_requests:
                        del active_requests[request_id]
                    return

                action_result = await rel_system.on_rp_action(
                    request['from_user_id'],
                    user.id,
                    request['command']
                )
                if action_result:
                    rel_message = f"\n\n{action_result}"


        if mode == 'rel':
            reactions = command_data.get('rel_reactions') or command_data.get('reactions')
        elif mode == 'private':
            reactions = command_data.get('private_reactions') or command_data.get('reactions')
        else:
            reactions = command_data.get('group_reactions') or command_data.get('reactions')

        if not reactions:
            reactions = ['взаимодействует 💕']

        reaction = random.choice(reactions)

        try:
            safe_user = escape_markdown_v2(user_display)
            safe_from = escape_markdown_v2(from_display)
            safe_command = escape_markdown_v2(request['command'])
            safe_reaction = escape_markdown_v2(f"{request['from_name']} {reaction}")
            safe_rel_message = escape_markdown_v2(rel_message) if rel_message else ""

            await query.edit_message_text(
                f"🎉 *{safe_user} СОГЛАСИЛСЯ\\(АСЬ\\)\\!*\n"
                f"👤 *От\\:* {safe_from}\n"
                f"🎯 *Кому\\:* {safe_user}\n"
                f"✨ *Действие\\:* {safe_command}\n"
                f"💫 {safe_reaction}{safe_rel_message}",
                parse_mode=ParseMode.MARKDOWN_V2
            )
        except Exception as e:
            logger.error(f"Markdown ошибка при принятии: {e}")
            await query.edit_message_text(
                f"🎉 {user_display} СОГЛАСИЛСЯ(АСЬ)!\n"
                f"👤 От: {from_display}\n"
                f"🎯 Кому: {user_display}\n"
                f"✨ Действие: {request['command']}\n"
                f"💫 {request['from_name']} {reaction}{rel_message}"
            )

        if request_id in active_requests:
            del active_requests[request_id]
        return


    if data.startswith('no_'):
        request_id = data[3:]

        if request_id not in active_requests:
            await query.answer("❌ Запрос больше не актуален", show_alert=True)
            return

        request = active_requests[request_id]

        target_username = request['target_username']
        user_username = user.username.lower() if user.username else user.first_name.lower()

        if (user_username != target_username and
            user.first_name.lower() != target_username and
            (not user.username or f"@{user.username.lower()}" != request['target_mention'].lower())):
            await query.answer("❌ Этот запрос адресован не вам!", show_alert=True)
            return

        from_display = f"@{request['from_username']}" if request['from_username'] else request['from_name']
        user_display = f"@{user.username}" if user.username else user.first_name

        try:
            safe_user = escape_markdown_v2(user_display)
            safe_from = escape_markdown_v2(from_display)
            safe_command = escape_markdown_v2(request['command'])

            await query.edit_message_text(
                f"🚫 *{safe_user} ОТКАЗАЛСЯ\\(АСЬ\\)\\!*\n"
                f"👤 *От\\:* {safe_from}\n"
                f"🎯 *Кому\\:* {safe_user}\n"
                f"✨ *Действие\\:* {safe_command}\n"
                f"❌ Запрос отклонен\\.",
                parse_mode=ParseMode.MARKDOWN_V2
            )
        except Exception as e:
            logger.error(f"Markdown ошибка при отказе: {e}")
            await query.edit_message_text(
                f"🚫 {user_display} ОТКАЗАЛСЯ(АСЬ)!\n"
                f"👤 От: {from_display}\n"
                f"🎯 Кому: {user_display}\n"
                f"✨ Действие: {request['command']}\n"
                f"❌ Запрос отклонен."
            )

        if request_id in active_requests:
            del active_requests[request_id]
        return


    if data.startswith('special_yes_'):
        request_id = data[12:]
        if request_id not in active_requests:
            await query.answer("❌ Запрос больше не актуален", show_alert=True)
            return
        request = active_requests[request_id]
        target_username = request['target_username']
        user_username = user.username.lower() if user.username else user.first_name.lower()
        if (user_username != target_username and
                user.first_name.lower() != target_username and
                (not user.username or f"@{user.username.lower()}" != request['target_mention'].lower())):
            await query.answer("❌ Этот запрос адресован не вам!", show_alert=True)
            return
        rel_system = context.bot_data.get('relationship_system')
        action_type = request.get('action_type', 'date')
        if rel_system:
            rel = rel_system.db.get_relationship(request['from_user_id'])
            if rel:
                action_data = {
                    'date': {'name': 'Свидание', 'emoji': '💑', 'energy': 10},
                    'movie': {'name': 'Сходить в кино', 'emoji': '🎬', 'energy': 15},
                    'restaurant': {'name': 'Сходить в ресторан', 'emoji': '🍽️', 'energy': 20},
                    'vacation': {'name': 'Поехать в отпуск', 'emoji': '✈️', 'energy': 30},
                }
                action_info = action_data.get(action_type, {})
                energy_gain = action_info.get('energy', 10)
                if user.id != rel['partner_id']:
                    await query.answer("❌ Это действие только для вашего партнёра.", show_alert=True)
                    return
                success, new_energy = rel_system.db.add_energy(
                    request['from_user_id'], rel['partner_id'], energy_gain
                )
                if success:
                    rel_system.db.update_special_cooldown(
                        request['from_user_id'], rel['partner_id'], action_type
                    )
                    success_level, new_level, leveled_up = rel_system.db.check_auto_level_up(
                        request['from_user_id'], rel['partner_id']
                    )
                    from_display = f"@{request['from_username']}" if request['from_username'] else request['from_name']
                    partner_name = await rel_system._get_username_by_id(user.id)
                    text = (
                        f"{action_info.get('emoji', '✨')} *{action_info.get('name', 'Действие')}!*\n"
                        f"👤 *От:* {from_display}\n"
                        f"🎯 *Кому:* {partner_name}\n"
                        f"💖 +{energy_gain} энергии\n"
                        f"⚡ Текущая энергия: {new_energy}/{MAX_ENERGY}"
                    )
                    if leveled_up:
                        level_text = RELATIONSHIP_LEVELS.get(new_level, f"Уровень {new_level}")
                        text += f"\n\n🎉 *АВТОПОВЫШЕНИЕ!* Новый уровень: {level_text}"
                    try:
                        await query.edit_message_text(text, parse_mode=ParseMode.MARKDOWN)
                    except Exception:
                        await query.edit_message_text(text)
                else:
                    await query.edit_message_text("❌ Ошибка при добавлении энергии.")
            else:
                await query.edit_message_text("❌ Отношения не найдены.", reply_markup=InlineKeyboardMarkup([]))
        else:
            await query.edit_message_text("❌ Система отношений недоступна.", reply_markup=InlineKeyboardMarkup([]))
        if request_id in active_requests:
            del active_requests[request_id]
        return


    if data.startswith('special_no_'):
        request_id = data[11:]

        if request_id not in active_requests:
            await query.answer("❌ Запрос больше не актуален", show_alert=True)
            return

        request = active_requests[request_id]

        target_username = request['target_username']
        user_username = user.username.lower() if user.username else user.first_name.lower()

        if (user_username != target_username and
            user.first_name.lower() != target_username and
            (not user.username or f"@{user.username.lower()}" != request['target_mention'].lower())):
            await query.answer("❌ Этот запрос адресован не вам!", show_alert=True)
            return

        from_display = f"@{request['from_username']}" if request['from_username'] else request['from_name']
        user_display = f"@{user.username}" if user.username else user.first_name

        await query.edit_message_text(
            f"🚫 {user_display} отказался(ась)!\n"
            f"👤 От: {from_display}\n"
            f"🎯 Кому: {user_display}\n"
            f"✨ Действие: {request['command']}\n"
            f"❌ Запрос отклонён."
        )

        if request_id in active_requests:
            del active_requests[request_id]
        return

    logger.warning(f"⚠️ Неизвестная кнопка: {data}")
    await query.answer("❌ Неизвестная команда кнопки", show_alert=True)
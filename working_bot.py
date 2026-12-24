import sys
import os
import httpx
import logging
import asyncio
import time

from state import BOT_TOKEN, BOT_USERNAME, MODULE_DIR
from whois_commands import whoi_command, whoyou_command


from admin_commands import (
    start_command, help_command, activate_me, get_my_id,
    show_cache, update_user_cache, find_user_iris,
    find_user_direct, list_users, user_stats,
    top_day, top_week, top_month, top_year, top_all,
    inactive_list
)

if MODULE_DIR not in sys.path:
    sys.path.insert(0, MODULE_DIR)

from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, InlineQueryHandler
from telegram.request import HTTPXRequest

try:
    from relationship_system import setup_relationship_system, RelationshipSystem, MAX_ENERGY, RELATIONSHIP_LEVELS, \
        START_ENERGY
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")


    def setup_relationship_system(app):
        return None


    RelationshipSystem = object
    MAX_ENERGY = 350
    RELATIONSHIP_LEVELS = {}
    START_ENERGY = 50

from commands_data import COMMANDS
from rp_commands import (
    button_handler, process_group_command, process_relationship_command,
    hug_command, kiss_command, pet_command, lick_command, bite_command,
    tea_command, cuddle_command, sleep_command, lay_command, treat_command,
    five_command, blanket_command, feed_command, wink_command, smile_command,
    tickle_command, spank_command, scratch_command, bonk_command, hit_command,
    bite2_command, hardbite_command, splash_command, bath_command,
    sex_command, fellate_command, muff_command, suckboobs_command,
    raise_command, forehead_command, cheek_command, belly_command,
    clothes_command, gift_command, massage_command, cook_command,
    makeup_command, picture_command, licknose_command, tie_command,
    diaper_command, anilingus_command
)
from message_handlers import handle_message, handle_private_message, inline_query

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def error_handler(update, context):
    logger.error("Ошибка при обработке обновления:", exc_info=context.error)
    from telegram.error import NetworkError
    if isinstance(context.error, NetworkError):
        logger.warning("🌐 Сетевая ошибка (автовосстановление): %s", context.error)
        return
    logger.error("⚠️ Необработанная ошибка: %s", context.error)


def register_all_handlers(application):
    application.add_error_handler(error_handler)

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))


    latin_commands = {
        "hug": hug_command, "kiss": kiss_command, "pet": pet_command,
        "lick": lick_command, "bite": bite_command, "tea": tea_command,
        "cuddle": cuddle_command, "sleep": sleep_command, "lay": lay_command,
        "treat": treat_command, "five": five_command, "blanket": blanket_command,
        "feed": feed_command, "wink": wink_command, "smile": smile_command,
        "tickle": tickle_command, "spank": spank_command, "scratch": scratch_command,
        "bonk": bonk_command, "hit": hit_command, "bite2": bite2_command,
        "hardbite": hardbite_command, "splash": splash_command, "bath": bath_command,
        "sex": sex_command, "fellate": fellate_command, "muff": muff_command,
        "suckboobs": suckboobs_command, "raise": raise_command,
        "forehead": forehead_command, "cheek": cheek_command, "belly": belly_command,
        "clothes": clothes_command, "gift": gift_command, "massage": massage_command,
        "cook": cook_command, "makeup": makeup_command, "picture": picture_command,
        "licknose": licknose_command, "tie": tie_command, "diaper": diaper_command,
        "anilingus": anilingus_command
    }
    for cmd_name, handler in latin_commands.items():
        application.add_handler(CommandHandler(cmd_name, handler))


    application.add_handler(CommandHandler("myid", get_my_id))
    application.add_handler(CommandHandler("cache", show_cache))
    application.add_handler(CommandHandler("activate", activate_me))
    application.add_handler(CommandHandler("finduser", find_user_iris))
    application.add_handler(CommandHandler("finddirect", find_user_direct))
    application.add_handler(CommandHandler("users", list_users))


    application.add_handler(CommandHandler("whois", whoi_command))
    application.add_handler(CommandHandler("whoi", whoi_command))
    application.add_handler(CommandHandler("whoyou", whoyou_command))
    application.add_handler(CommandHandler("mystats", user_stats))

    application.add_handler(CommandHandler("top_day", top_day))
    application.add_handler(CommandHandler("top_week", top_week))
    application.add_handler(CommandHandler("top_month", top_month))
    application.add_handler(CommandHandler("top_year", top_year))
    application.add_handler(CommandHandler("top_all", top_all))
    application.add_handler(CommandHandler("inactive_list", inactive_list))


    rel_system = setup_relationship_system(application)
    application.bot_data['relationship_system'] = rel_system

    def make_rel_handler(command_name):
        async def rel_handler(update, context):
            await process_relationship_command(update, context, command_name)

        return rel_handler

    for cmd_name, cmd_data in COMMANDS.items():
        if cmd_data.get('type') not in ('relationship', 'relationship_auto'):
            application.add_handler(
                CommandHandler(f"rel_{cmd_data['latin']}", make_rel_handler(cmd_name))
            )

    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(InlineQueryHandler(inline_query))

    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
        handle_private_message
    ))
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_message
    ))
    application.add_handler(MessageHandler(filters.ALL, update_user_cache), group=-1)


def main() -> None:
    print(f"🚀 ЗАПУСК БОТА @{BOT_USERNAME}")

    retry_delay = 10
    attempt = 0

    while True:
        attempt += 1
        try:
            print(f"🔄 Попытка подключения #{attempt}...")

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)


            application = Application.builder().token(BOT_TOKEN).build()

            register_all_handlers(application)

            print(f"✅ Бот запущен! Команд: {len(COMMANDS)}")
            application.run_polling(drop_pending_updates=True, poll_interval=2.0)

        except Exception as e:
            error_name = type(e).__name__
            print(f"❌ Ошибка #{attempt}: {error_name} - {e}")

            if 'Timeout' in error_name or 'Network' in error_name or 'TimedOut' in error_name or 'ConnectError' in error_name:
                print(f"⏳ Сетевая ошибка. Ждём {retry_delay} секунд и пробуем снова...")
                time.sleep(retry_delay)
                continue
            else:
                print(f"⚠️ Критическая ошибка, не связанная с сетью. Выход.")
                break

    print("🛑 Бот остановлен.")


if __name__ == '__main__':
    main()
    print("🛑 Бот остановлен.")

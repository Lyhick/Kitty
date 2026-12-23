import subprocess
import time
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BOT_FILE = os.path.join(BASE_DIR, "working_bot.py")

SELF_FILE = os.path.abspath(__file__)

RESTART_SECONDS = 3600

STOP_TIMEOUT = 15

os.chdir(BASE_DIR)

env = os.environ.copy()
env["PYTHONUNBUFFERED"] = "1"

print("🤖 run_forever: старт")
print(f"Рабочая директория: {BASE_DIR}")
print(f"Python: {sys.executable}")
print(f"Файл бота: {BOT_FILE}")
print(f"Интервал перезапуска: {RESTART_SECONDS} секунд")

proc = None

try:
    print("\n" + "=" * 50)
    print(f"🔄 Запуск бота: {time.ctime()}")
    print("=" * 50)

    proc = subprocess.Popen(
        [sys.executable, "-u", BOT_FILE],
        cwd=BASE_DIR,
        env=env
    )

    try:
        return_code = proc.wait(timeout=RESTART_SECONDS)
        print(f"✅ Бот завершился сам. Код возврата: {return_code}")

    except subprocess.TimeoutExpired:
        print("⏰ Пришло время планового перезапуска.")

        proc.terminate()

        try:
            proc.wait(timeout=STOP_TIMEOUT)
            print("✅ Бот остановлен.")
        except subprocess.TimeoutExpired:
            print("⚠️ Бот не остановился сам, убиваю процесс.")
            proc.kill()

except KeyboardInterrupt:
    print("\n⏹️ Остановлено пользователем")

    if proc:
        proc.terminate()
        try:
            proc.wait(timeout=STOP_TIMEOUT)
        except Exception:
            proc.kill()

    sys.exit(0)

except Exception as e:
    print(f"⚠️ Ошибка: {e}")
    time.sleep(5)

print("🔁 Перезапуск run_forever.py через 5 секунд...")
time.sleep(5)

os.execve(
    sys.executable,
    [sys.executable, "-u", SELF_FILE],
    env
)
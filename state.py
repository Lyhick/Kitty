import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

BOT_TOKEN = os.environ["BOT_TOKEN"]
BOT_USERNAME = 'kitty_mili_bot'
MODULE_DIR = str(Path(__file__).parent)

active_requests = {}
user_cache = {}
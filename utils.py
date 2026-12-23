import hashlib
import random
from datetime import datetime


def generate_request_id():
    return hashlib.md5(f"{datetime.now().timestamp()}{random.random()}".encode()).hexdigest()[:10]


def escape_markdown_v2(text):
    if not text:
        return text
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    result = []
    for char in text:
        if char in escape_chars:
            result.append('\\' + char)
        else:
            result.append(char)
    return ''.join(result)
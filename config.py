import os
from pathlib import Path

# Пути
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"

ADMINS_FILE = DATA_DIR / "admins" / "admins.txt"
USERS_FILE = DATA_DIR / "users" / "users.txt"
CREATION_FILE = DATA_DIR / "system" / "creation_date.txt"
FORWARD_FILE = DATA_DIR / "system" / "forward_map.json"
REQUESTS_FILE = DATA_DIR / "system" / "requests.json"

# Пароли
ADMIN_PASSWORD = "cold shine"
USER_PASSWORD = "errorr"

# ID владельца
OWNER_ID = None

# ID группы
ADMIN_GROUP_ID = -1004426618768

# Токен
BOT_TOKEN = os.getenv("BOT_TOKEN")
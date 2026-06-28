import asyncio
import logging
import sys
from pathlib import Path

# Добавляем папку src в путь импорта
sys.path.insert(0, str(Path(__file__).parent))

from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
import os


# ============================================================
# 🎨 НАСТРОЙКА КРАСИВЫХ ЛОГОВ
# ============================================================

# Цвета для консоли
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'
    GRAY = '\033[90m'


class CustomFormatter(logging.Formatter):
    """Кастомный форматтер для цветных логов"""

    def format(self, record):
        # Цвета для разных уровней
        level_colors = {
            'DEBUG': Colors.GRAY,
            'INFO': Colors.GREEN,
            'WARNING': Colors.YELLOW,
            'ERROR': Colors.RED,
            'CRITICAL': Colors.RED + Colors.BOLD,
        }

        # Эмодзи для разных типов сообщений
        level_emojis = {
            'DEBUG': '🔍',
            'INFO': '✅',
            'WARNING': '⚠️',
            'ERROR': '❌',
            'CRITICAL': '🔥',
        }

        # Получаем цвет для уровня
        color = level_colors.get(record.levelname, Colors.END)
        emoji = level_emojis.get(record.levelname, '')

        # Форматируем время (ДД.ММ ЧЧ:ММ:СС)
        time = self.formatTime(record, '%d.%m %H:%M:%S')

        # Имя логгера (укорачиваем)
        logger_name = record.name.split('.')[-1]
        if logger_name == '__main__':
            logger_name = 'MAIN'
        elif logger_name == 'handlers':
            logger_name = 'CMD'
        elif logger_name == 'dispatcher':
            logger_name = 'DISP'
        elif logger_name == 'bot':
            logger_name = 'BOT'
        elif logger_name == 'user_utils':
            logger_name = 'USER'
        elif logger_name == 'admin_utils':
            logger_name = 'ADMIN'
        elif logger_name == 'requests_utils':
            logger_name = 'REQ'
        else:
            logger_name = logger_name[:8].upper()

        # Формируем финальную строку
        log_line = (
            f"{Colors.GRAY}{time}{Colors.END} "
            f"[{color}{record.levelname}{Colors.END}] "
            f"{Colors.CYAN}{logger_name}{Colors.END} | "
            f"{emoji} {record.getMessage()}"
        )

        return log_line


# Настройка логгера
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Удаляем старые хендлеры
for handler in logger.handlers[:]:
    logger.removeHandler(handler)

# Создаём новый хендлер с цветным форматированием
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(CustomFormatter())
logger.addHandler(console_handler)

# Настраиваем логи для библиотек (меньше спама)
logging.getLogger('aiogram').setLevel(logging.WARNING)
logging.getLogger('aiohttp').setLevel(logging.WARNING)
logging.getLogger('urllib3').setLevel(logging.WARNING)

# Свой логгер для приложения
log = logging.getLogger(__name__)

# ============================================================
# ЗАГРУЗКА ТОКЕНА
# ============================================================

load_dotenv(Path(__file__).parent.parent / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    log.error("❌ Токен не найден! Создайте .env с BOT_TOKEN")
    sys.exit(1)

# ============================================================
# ЗАПУСК БОТА
# ============================================================

from handlers import router
from utils.file_utils import ensure_dirs, get_creation_date

ensure_dirs()
get_creation_date()

dp = Dispatcher()
dp.include_router(router)


async def main():
    bot = Bot(token=BOT_TOKEN)

    log.info("=" * 50)
    log.info("🚀 Бот запущен и готов к работе!")
    log.info(f"🤖 Бот: @REG_sf_BOT")
    log.info(f"📅 Дата создания: {get_creation_date()}")
    log.info("📡 Ожидание сообщений...")
    log.info("=" * 50)

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("👋 Бот остановлен")
    except Exception as e:
        log.error(f"❌ Ошибка: {e}")
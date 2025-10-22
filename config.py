import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8294860336:AAG7LLBN95lGD_pRHpiw-eOKg8Lv3wawlJ4')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '1483967947')  # ID группы/канала для отправки отчетов

# Yandex Wordstat API Configuration - ВАШИ РЕАЛЬНЫЕ ДАННЫЕ
YANDEX_CLIENT_ID = os.getenv('YANDEX_CLIENT_ID', '8aefa60fdd3f43d594b651231e693b6a')
YANDEX_CLIENT_SECRET = os.getenv('YANDEX_CLIENT_SECRET', '6792103c372944f88296c1e0a05650dc')
YANDEX_REDIRECT_URI = os.getenv('YANDEX_REDIRECT_URI', 'https://oauth.yandex.ru/verification_code')

# API endpoints
YANDEX_OAUTH_URL = "https://oauth.yandex.ru/authorize"
YANDEX_TOKEN_URL = "https://oauth.yandex.ru/token"
YANDEX_WORDSTAT_URL = "https://api.wordstat.yandex.net"
YANDEX_DIRECT_API_URL = "https://api.direct.yandex.ru/json/v4/jsonrpc"  # JSON-RPC v4 for WordstatReport
YANDEX_DIRECT_CLIENT_LOGIN = os.getenv('YANDEX_DIRECT_CLIENT_LOGIN', 'zarik.merser') # Client login for Direct API
YANDEX_KBR_REGION_IDS = [11013, -30]  # Кабардино-Балкарская Республика, исключая Нальчик

# DeepSeek (f5ai) API
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'eyJ0eXAiOiJKV1QiLCJqdGkiOiI2OGRkYWIwODNiMzExNjlhMDUwZDQwZjQiLCJhbGciOiJIUzI1NiJ9.eyJqdGkiOiI2OGRkYWIwODNiMzExNjlhMDUwZDQwZjQiLCJhY2NvdW50X2lkIjo5NzU5LCJpc3MiOiJodHRwczovL2FwcC5mNWFpLnJ1IiwiYXVkIjoiaHR0cHM6Ly9hcGkuZjVhaS5ydSIsImlhdCI6MTc1OTM1NzcwNCwibmJmIjoxNzU5MzU3NzA0LCJzY29wZXMiOlsiY2hhdHMiXX0.qt2sQvgkPDEpZMlj1FRKLK8CQvbFJo4IziXfsqcXiTs')
DEEPSEEK_API_URL = os.getenv('DEEPSEEK_API_URL', 'https://api.f5ai.ru/v1/chat/completions')

# API limits (получены от Яндекс)
API_RATE_LIMIT_PER_SECOND = 10
API_RATE_LIMIT_PER_DAY = 1000

# Database Configuration
DATABASE_PATH = 'wordstat_data.db'

# Monitoring Configuration - Врачи стационаров Кабардино-Балкарская Республика
KEYWORDS = [
    'врач терапевт',
    'врач кардиолог',
    'врач невролог',
    'врач хирург',
    'врач гинеколог',
    'врач педиатр',
    'врач окулист',
    'врач лор',
    'врач уролог',
    'врач эндокринолог',
    'врач гастроэнтеролог',
    'врач дерматолог',
    'врач онколог',
    'врач психиатр',
    'врач травматолог'
]

# Настройки региона
DEFAULT_REGION = "Кабардино-Балкарская Республика"
REGION_CODE = "kbr"  # Код региона для Яндекс.Вордстат

# Scraping Configuration
HEADLESS_BROWSER = True
DELAY_BETWEEN_REQUESTS = 2  # секунды
MAX_RETRIES = 3

# Report Configuration
REPORT_FORMATS = {
    'day': 'За день',
    'week': 'За неделю',
    'month': 'За месяц',
    'quarter': 'За 3 месяца',
    'half_year': 'За 6 месяцев',
    'year': 'За год'
}

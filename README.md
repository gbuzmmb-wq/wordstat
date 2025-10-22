# 🤖 Яндекс Вордстат Бот - Медицинская Аналитическая Система

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Telegram](https://img.shields.io/badge/Telegram-Bot-blue.svg)](https://telegram.org)
[![Yandex API](https://img.shields.io/badge/Yandex-Wordstat%20API-red.svg)](https://yandex.ru/dev/direct/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Telegram бот для получения реальной статистики поисковых запросов по медицинским специальностям через Яндекс Wordstat API.

## Описание

Telegram бот для получения реальной статистики поисковых запросов по медицинским специальностям через Яндекс Wordstat API.

## Возможности

- 🔐 OAuth авторизация в Яндекс API
- 📊 Получение реальных данных из Яндекс Wordstat
- 🏥 Аналитика по врачам стационаров Кабардино-Балкарской Республики
- 📈 Статистика по периодам (день, неделя, месяц, полгода, год)
- ⚡ Соблюдение лимитов API (10 запросов/сек, 1000 запросов/день)
- 💾 Сохранение данных в SQLite базе данных

## 🚀 Быстрый старт

### Вариант 1: Локальная установка

#### 1. Клонирование репозитория

```bash
git clone https://github.com/yourusername/yandex-wordstat-bot.git
cd yandex-wordstat-bot
```

#### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

#### 3. Настройка переменных окружения

Скопируйте файл примера и заполните ваши данные:

```bash
cp env.example .env
```

Отредактируйте файл `.env`:

```env
# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Yandex Wordstat API Configuration
YANDEX_CLIENT_ID=your_yandex_client_id
YANDEX_CLIENT_SECRET=your_yandex_client_secret
YANDEX_REDIRECT_URI=https://oauth.yandex.ru/verification_code

# Database Configuration
DATABASE_PATH=wordstat_data.db
```

### Вариант 2: Docker (Рекомендуется)

#### 1. Клонирование и настройка

```bash
git clone https://github.com/yourusername/yandex-wordstat-bot.git
cd yandex-wordstat-bot
cp env.example .env
# Отредактируйте .env файл
```

#### 2. Запуск через Docker Compose

```bash
docker-compose up -d
```

#### 3. Просмотр логов

```bash
docker-compose logs -f
```

### Вариант 3: Развертывание на VPS/Сервере

#### 1. Подготовка сервера

```bash
# Обновление системы
sudo apt update && sudo apt upgrade -y

# Установка Python и pip
sudo apt install python3 python3-pip python3-venv -y

# Установка Git
sudo apt install git -y
```

#### 2. Клонирование и настройка

```bash
# Клонирование репозитория
git clone https://github.com/yourusername/yandex-wordstat-bot.git
cd yandex-wordstat-bot

# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Настройка переменных окружения
cp env.example .env
nano .env  # Отредактируйте файл
```

#### 3. Создание systemd сервиса

Создайте файл `/etc/systemd/system/yandex-bot.service`:

```ini
[Unit]
Description=Yandex Wordstat Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/yandex-wordstat-bot
Environment=PATH=/path/to/yandex-wordstat-bot/venv/bin
ExecStart=/path/to/yandex-wordstat-bot/venv/bin/python yandex_wordstat_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### 4. Запуск сервиса

```bash
sudo systemctl daemon-reload
sudo systemctl enable yandex-bot
sudo systemctl start yandex-bot
sudo systemctl status yandex-bot
```

## 🔑 Получение API ключей

### 1. Telegram Bot Token

1. Найдите [@BotFather](https://t.me/BotFather) в Telegram
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен

### 2. Yandex Wordstat API

1. Перейдите на [Яндекс.Директ API](https://yandex.ru/dev/direct/)
2. Создайте приложение
3. Получите `Client ID` и `Client Secret`
4. Настройте `Redirect URI`: `https://oauth.yandex.ru/verification_code`

### 3. Chat ID (опционально)

1. Найдите [@userinfobot](https://t.me/userinfobot) в Telegram
2. Отправьте любое сообщение
3. Скопируйте ваш Chat ID

## Использование

### Запуск бота

```bash
python yandex_wordstat_bot.py
```

### Команды бота

- `/start` - Запуск бота и проверка авторизации
- `/auth` - Получение ссылки для авторизации в Яндекс API
- `/token <код>` - Ввод кода авторизации
- `/status` - Проверка статуса авторизации и лимитов API
- `/help` - Справка по командам

### Процесс авторизации

1. Отправьте команду `/auth` боту
2. Перейдите по полученной ссылке
3. Авторизуйтесь в Яндекс
4. Скопируйте код авторизации
5. Отправьте код боту командой `/token <код>` или просто как сообщение

## API Лимиты

- ⚡ **10 запросов в секунду**
- 📅 **1000 запросов в сутки**
- 🔄 Автоматический сброс счетчика в новый день

## Архитектура

### Основные компоненты

- `YandexWordstatAPI` - Класс для работы с Яндекс Wordstat API
- `MedicalDatabase` - Управление базой данных SQLite
- `YandexWordstatBot` - Основной класс Telegram бота

### База данных

- `keyword_stats` - Статистика по ключевым словам
- `query_history` - История запросов
- `user_tokens` - Токены пользователей для авторизации

## Мониторинг

Бот отслеживает следующие медицинские специальности:

- Врач терапевт
- Врач кардиолог
- Врач невролог
- Врач хирург
- Врач гинеколог
- Врач педиатр
- Врач окулист
- Врач лор
- Врач дерматолог
- Врач уролог
- Врач эндокринолог
- Врач психиатр
- Врач онколог
- Врач гастроэнтеролог
- Врач травматолог

## Логирование

Все события записываются в файл `yandex_wordstat_bot.log` с уровнем INFO.

## Безопасность

- Токены пользователей хранятся в зашифрованном виде в базе данных
- Использование переменных окружения для конфиденциальных данных
- Соблюдение лимитов API для предотвращения блокировки

## Поддержка

При возникновении проблем проверьте:

1. Статус авторизации командой `/status`
2. Логи в файле `yandex_wordstat_bot.log`
3. Правильность настроек в файле `.env`

## 🤝 Контрибуция

Мы приветствуем вклад в развитие проекта! Пожалуйста, следуйте этим шагам:

1. **Fork** репозитория
2. Создайте **feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit** изменения (`git commit -m 'Add amazing feature'`)
4. **Push** в branch (`git push origin feature/amazing-feature`)
5. Откройте **Pull Request**

### Правила контрибуции

- Следуйте стилю кода проекта
- Добавляйте тесты для новых функций
- Обновляйте документацию при необходимости
- Используйте понятные названия коммитов

## 🐛 Сообщение об ошибках

Если вы нашли ошибку, пожалуйста:

1. Проверьте, что ошибка еще не была зарегистрирована в [Issues](https://github.com/yourusername/yandex-wordstat-bot/issues)
2. Создайте новое issue с подробным описанием
3. Приложите логи и шаги для воспроизведения

## 📄 Лицензия

Этот проект лицензирован под MIT License - см. файл [LICENSE](LICENSE) для деталей.

## 🙏 Благодарности

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) - отличная библиотека для Telegram ботов
- [Yandex Direct API](https://yandex.ru/dev/direct/) - API для работы с Яндекс.Директ
- [aiohttp](https://github.com/aio-libs/aiohttp) - асинхронный HTTP клиент

## 📞 Поддержка

Если у вас есть вопросы или нужна помощь:

- 📧 Email: your-email@example.com
- 💬 Telegram: [@yourusername](https://t.me/yourusername)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/yandex-wordstat-bot/issues)

---

⭐ **Если проект был полезен, поставьте звезду!** ⭐

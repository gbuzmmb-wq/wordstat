# 🚀 Инструкции по загрузке на GitHub

## ✅ Проект готов к загрузке на GitHub!

Ваш проект полностью подготовлен для публикации на GitHub. Все необходимые файлы созданы и настроены.

## 📁 Созданные файлы

### Основные файлы проекта

- ✅ `yandex_wordstat_bot.py` - основной файл бота
- ✅ `config.py` - конфигурация
- ✅ `database.py` - работа с базой данных
- ✅ `requirements.txt` - зависимости Python

### Файлы для GitHub

- ✅ `.gitignore` - исключения для Git
- ✅ `env.example` - пример переменных окружения
- ✅ `README.md` - обновленная документация
- ✅ `LICENSE` - лицензия MIT
- ✅ `SECURITY.md` - политика безопасности
- ✅ `CONTRIBUTING.md` - руководство для контрибьюторов

### Docker файлы

- ✅ `Dockerfile` - контейнеризация приложения
- ✅ `docker-compose.yml` - оркестрация контейнеров
- ✅ `.dockerignore` - исключения для Docker

### CI/CD

- ✅ `.github/workflows/ci.yml` - автоматическое тестирование

### Скрипты запуска

- ✅ `start.sh` - скрипт запуска для Linux/Mac
- ✅ `start.bat` - скрипт запуска для Windows

## 🔧 Шаги для загрузки на GitHub

### 1. Создание репозитория на GitHub

1. Перейдите на [GitHub.com](https://github.com)
2. Нажмите кнопку **"New repository"**
3. Заполните данные:
   - **Repository name**: `yandex-wordstat-bot`
   - **Description**: `Telegram bot for Yandex Wordstat API medical analytics`
   - **Visibility**: Public (или Private)
   - **Initialize**: НЕ ставьте галочки (у нас уже есть файлы)

### 2. Инициализация Git в проекте

```bash
# Перейдите в папку проекта
cd /path/to/your/project

# Инициализация Git
git init

# Добавление всех файлов
git add .

# Первый коммит
git commit -m "Initial commit: Yandex Wordstat Bot with full GitHub setup"

# Добавление удаленного репозитория
git remote add origin https://github.com/yourusername/yandex-wordstat-bot.git

# Отправка на GitHub
git push -u origin main
```

### 3. Настройка репозитория

После загрузки настройте:

1. **Описание репозитория** в настройках
2. **Topics** (теги): `telegram-bot`, `yandex-api`, `wordstat`, `medical-analytics`, `python`
3. **Website** (если есть)
4. **Issues** и **Discussions** включить

### 4. Настройка GitHub Pages (опционально)

Если хотите создать сайт документации:

1. Перейдите в **Settings** → **Pages**
2. Выберите **Source**: Deploy from a branch
3. Выберите **Branch**: main
4. Выберите **Folder**: / (root)

## 🔐 Настройка секретов

### GitHub Secrets

В настройках репозитория добавьте секреты для CI/CD:

1. **Settings** → **Secrets and variables** → **Actions**
2. Добавьте:
   - `TELEGRAM_BOT_TOKEN`
   - `YANDEX_CLIENT_ID`
   - `YANDEX_CLIENT_SECRET`

### Environment Variables

Для локальной разработки:

```bash
# Скопируйте пример
cp env.example .env

# Отредактируйте файл
nano .env
```

## 🚀 Варианты развертывания

### 1. Локальная разработка

```bash
# Клонирование
git clone https://github.com/yourusername/yandex-wordstat-bot.git
cd yandex-wordstat-bot

# Быстрый запуск
chmod +x start.sh
./start.sh
```

### 2. Docker

```bash
# Клонирование
git clone https://github.com/yourusername/yandex-wordstat-bot.git
cd yandex-wordstat-bot

# Настройка
cp env.example .env
# Отредактируйте .env

# Запуск
docker-compose up -d
```

### 3. VPS/Сервер

```bash
# На сервере
git clone https://github.com/yourusername/yandex-wordstat-bot.git
cd yandex-wordstat-bot

# Установка
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Настройка
cp env.example .env
nano .env

# Запуск
python yandex_wordstat_bot.py
```

## 📊 Мониторинг

### GitHub Actions

После загрузки на GitHub автоматически запустится CI/CD pipeline:

- ✅ Тестирование на Python 3.8-3.11
- ✅ Проверка стиля кода (flake8, black)
- ✅ Сканирование безопасности (safety, bandit)
- ✅ Сборка Docker образа

### Логи

```bash
# Просмотр логов Docker
docker-compose logs -f

# Просмотр логов systemd
sudo journalctl -u yandex-bot -f
```

## 🎯 Следующие шаги

1. **Загрузите проект на GitHub** по инструкции выше
2. **Настройте переменные окружения** в `.env`
3. **Протестируйте локально** с помощью `start.sh` или `start.bat`
4. **Разверните на сервере** или используйте Docker
5. **Создайте Issues** для планирования развития
6. **Пригласите контрибьюторов** через GitHub

## 🎉 Готово!

Ваш проект полностью готов для публикации на GitHub и будет работать в любой среде!

**Удачи с вашим проектом!** 🚀

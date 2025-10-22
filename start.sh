#!/bin/bash

# Yandex Wordstat Bot - Quick Start Script
# Скрипт для быстрого запуска бота

set -e

echo "🤖 Yandex Wordstat Bot - Quick Start"
echo "=================================="

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 не найден. Пожалуйста, установите Python 3.8+"
    exit 1
fi

echo "✅ Python найден: $(python3 --version)"

# Проверка pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 не найден. Пожалуйста, установите pip"
    exit 1
fi

echo "✅ pip найден: $(pip3 --version)"

# Создание виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv
fi

echo "✅ Виртуальное окружение готово"

# Активация виртуального окружения
echo "🔄 Активация виртуального окружения..."
source venv/bin/activate

# Установка зависимостей
echo "📥 Установка зависимостей..."
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Зависимости установлены"

# Проверка файла конфигурации
if [ ! -f ".env" ]; then
    echo "⚠️  Файл .env не найден"
    if [ -f "env.example" ]; then
        echo "📋 Копирование примера конфигурации..."
        cp env.example .env
        echo "✅ Файл .env создан из примера"
        echo "🔧 Пожалуйста, отредактируйте файл .env с вашими данными"
        echo "   nano .env"
        echo ""
        echo "📝 Необходимые переменные:"
        echo "   - TELEGRAM_BOT_TOKEN"
        echo "   - YANDEX_CLIENT_ID"
        echo "   - YANDEX_CLIENT_SECRET"
        echo ""
        read -p "Нажмите Enter после настройки .env файла..."
    else
        echo "❌ Файл env.example не найден"
        exit 1
    fi
fi

echo "✅ Конфигурация готова"

# Проверка основных переменных
echo "🔍 Проверка конфигурации..."
if grep -q "your_telegram_bot_token" .env; then
    echo "⚠️  Пожалуйста, настройте TELEGRAM_BOT_TOKEN в файле .env"
    exit 1
fi

if grep -q "your_yandex_client_id" .env; then
    echo "⚠️  Пожалуйста, настройте YANDEX_CLIENT_ID в файле .env"
    exit 1
fi

echo "✅ Конфигурация проверена"

# Запуск тестов (опционально)
read -p "🧪 Запустить тесты? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🧪 Запуск тестов..."
    python -m pytest test_*.py -v || echo "⚠️  Некоторые тесты не прошли"
fi

# Запуск бота
echo "🚀 Запуск бота..."
echo "💡 Для остановки нажмите Ctrl+C"
echo ""

python yandex_wordstat_bot.py

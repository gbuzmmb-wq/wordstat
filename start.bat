@echo off
REM Yandex Wordstat Bot - Quick Start Script for Windows
REM Скрипт для быстрого запуска бота на Windows

echo 🤖 Yandex Wordstat Bot - Quick Start
echo ==================================

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не найден. Пожалуйста, установите Python 3.8+
    pause
    exit /b 1
)

echo ✅ Python найден
python --version

REM Проверка pip
pip --version >nul 2>&1
if errorlevel 1 (
    echo ❌ pip не найден. Пожалуйста, установите pip
    pause
    exit /b 1
)

echo ✅ pip найден
pip --version

REM Создание виртуального окружения
if not exist "venv" (
    echo 📦 Создание виртуального окружения...
    python -m venv venv
)

echo ✅ Виртуальное окружение готово

REM Активация виртуального окружения
echo 🔄 Активация виртуального окружения...
call venv\Scripts\activate.bat

REM Установка зависимостей
echo 📥 Установка зависимостей...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo ✅ Зависимости установлены

REM Проверка файла конфигурации
if not exist ".env" (
    echo ⚠️  Файл .env не найден
    if exist "env.example" (
        echo 📋 Копирование примера конфигурации...
        copy env.example .env
        echo ✅ Файл .env создан из примера
        echo 🔧 Пожалуйста, отредактируйте файл .env с вашими данными
        echo    notepad .env
        echo.
        echo 📝 Необходимые переменные:
        echo    - TELEGRAM_BOT_TOKEN
        echo    - YANDEX_CLIENT_ID
        echo    - YANDEX_CLIENT_SECRET
        echo.
        pause
    ) else (
        echo ❌ Файл env.example не найден
        pause
        exit /b 1
    )
)

echo ✅ Конфигурация готова

REM Проверка основных переменных
echo 🔍 Проверка конфигурации...
findstr /C:"your_telegram_bot_token" .env >nul
if not errorlevel 1 (
    echo ⚠️  Пожалуйста, настройте TELEGRAM_BOT_TOKEN в файле .env
    pause
    exit /b 1
)

findstr /C:"your_yandex_client_id" .env >nul
if not errorlevel 1 (
    echo ⚠️  Пожалуйста, настройте YANDEX_CLIENT_ID в файле .env
    pause
    exit /b 1
)

echo ✅ Конфигурация проверена

REM Запуск тестов (опционально)
set /p run_tests="🧪 Запустить тесты? (y/N): "
if /i "%run_tests%"=="y" (
    echo 🧪 Запуск тестов...
    python -m pytest test_*.py -v
    if errorlevel 1 echo ⚠️  Некоторые тесты не прошли
)

REM Запуск бота
echo 🚀 Запуск бота...
echo 💡 Для остановки нажмите Ctrl+C
echo.

python yandex_wordstat_bot.py

pause

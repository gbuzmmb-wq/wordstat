#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки интеграции с Яндекс Wordstat API
"""

import asyncio
import logging
from yandex_wordstat_bot import YandexWordstatAPI

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_api():
    """Тестирование API"""
    api = YandexWordstatAPI()

    try:
        # Получаем URL для авторизации
        auth_url = await api.get_authorization_url()
        print(f"🔗 URL для авторизации: {auth_url}")

        # Запрашиваем код авторизации
        auth_code = input("📝 Введите код авторизации: ").strip()

        if not auth_code:
            print("❌ Код авторизации не введен")
            return

        # Обмениваем код на токен
        print("🔄 Обмениваю код на токен...")
        access_token = await api.exchange_code_for_token(auth_code)

        if access_token:
            print("✅ Токен получен успешно!")

            # Тестируем получение данных
            print("📊 Тестирую получение данных Wordstat...")
            test_query = "врач терапевт"
            data = await api.get_wordstat_data(test_query)

            if data:
                print(f"✅ Данные получены для запроса '{test_query}':")
                print(f"   Всего показов: {data['total_impressions']}")
                print(f"   Количество запросов: {len(data['queries'])}")

                if data['queries']:
                    print("   Топ запросы:")
                    for i, query in enumerate(data['queries'][:5], 1):
                        print(f"     {i}. {query['query']} - {query['impressions']} показов")
            else:
                print("❌ Не удалось получить данные")
        else:
            print("❌ Ошибка получения токена")

    except Exception as e:
        logger.error(f"Ошибка тестирования: {e}")

    finally:
        await api.close()

if __name__ == "__main__":
    print("🧪 Тестирование Яндекс Wordstat API")
    print("=" * 50)
    asyncio.run(test_api())


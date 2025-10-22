#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тест URL авторизации
"""

import asyncio
from yandex_wordstat_bot import YandexWordstatAPI

async def test_auth_url():
    """Тестирование URL авторизации"""
    api = YandexWordstatAPI()

    try:
        auth_url = await api.get_authorization_url()
        print(f"URL авторизации: {auth_url}")

        # Проверяем, что URL содержит все необходимые параметры
        required_params = ['response_type=code', 'client_id=', 'redirect_uri=', 'scope=direct']

        for param in required_params:
            if param in auth_url:
                print(f"OK: Параметр '{param}' найден в URL")
            else:
                print(f"ERROR: Параметр '{param}' НЕ найден в URL!")

        print("\nПроверьте URL в браузере:")
        print("1. Скопируйте URL выше")
        print("2. Откройте в браузере")
        print("3. Авторизуйтесь в Яндекс")
        print("4. Скопируйте код авторизации")

    except Exception as e:
        print(f"Ошибка: {e}")

    finally:
        await api.close()

if __name__ == "__main__":
    asyncio.run(test_auth_url())


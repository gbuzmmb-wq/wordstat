#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тест конфигурации для проверки переменных
"""

import config

def test_config():
    """Тестирование конфигурации"""
    print("Проверка конфигурации:")
    print(f"TELEGRAM_BOT_TOKEN: {config.TELEGRAM_BOT_TOKEN[:20]}...")
    print(f"YANDEX_CLIENT_ID: {config.YANDEX_CLIENT_ID}")
    print(f"YANDEX_CLIENT_SECRET: {config.YANDEX_CLIENT_SECRET[:10]}...")
    print(f"YANDEX_REDIRECT_URI: {config.YANDEX_REDIRECT_URI}")
    print(f"YANDEX_OAUTH_URL: {config.YANDEX_OAUTH_URL}")
    print(f"YANDEX_TOKEN_URL: {config.YANDEX_TOKEN_URL}")
    print(f"YANDEX_WORDSTAT_URL: {config.YANDEX_WORDSTAT_URL}")

    # Проверяем, что все значения не пустые
    if not config.YANDEX_CLIENT_ID:
        print("ERROR: YANDEX_CLIENT_ID пустой!")
        return False

    if not config.YANDEX_CLIENT_SECRET:
        print("ERROR: YANDEX_CLIENT_SECRET пустой!")
        return False

    if not config.YANDEX_REDIRECT_URI:
        print("ERROR: YANDEX_REDIRECT_URI пустой!")
        return False

    print("OK: Все конфигурационные параметры загружены корректно!")
    return True

if __name__ == "__main__":
    test_config()

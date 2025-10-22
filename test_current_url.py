#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тест текущего URL авторизации
"""

import config
from urllib.parse import urlencode

def test_current_auth_url():
    """Тестирование текущего URL авторизации"""

    print(f"Client ID: {config.YANDEX_CLIENT_ID}")
    print(f"Client Secret: {config.YANDEX_CLIENT_SECRET[:10]}...")
    print(f"Redirect URI: {config.YANDEX_REDIRECT_URI}")
    print()

    params = {
        'response_type': 'code',
        'client_id': config.YANDEX_CLIENT_ID,
        'redirect_uri': config.YANDEX_REDIRECT_URI,
        'scope': 'direct'
    }

    query_string = urlencode(params)
    auth_url = f"{config.YANDEX_OAUTH_URL}?{query_string}"

    print("Текущий URL авторизации:")
    print(auth_url)
    print()

    print("Инструкции:")
    print("1. Скопируйте URL выше")
    print("2. Откройте в браузере")
    print("3. Авторизуйтесь в Яндекс")
    print("4. Скопируйте код авторизации")
    print("5. Отправьте боту")
    print()

    print("Если возникает ошибка 400:")
    print("- Проверьте настройки приложения в Яндекс OAuth")
    print("- Убедитесь, что Redirect URI совпадает с настройками")
    print("- Проверьте, что приложение активно и имеет права на Direct API")

if __name__ == "__main__":
    test_current_auth_url()


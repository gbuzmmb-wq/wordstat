#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Альтернативный тест с разными Redirect URI
"""

import asyncio
from urllib.parse import urlencode
import config

async def test_different_redirect_uris():
    """Тестирование разных Redirect URI"""

    redirect_uris = [
        "https://oauth.yandex.ru/verification_code",
        "urn:ietf:wg:oauth:2.0:oob",
        "http://localhost:8080/callback"
    ]

    for redirect_uri in redirect_uris:
        print(f"\nТестирую Redirect URI: {redirect_uri}")

        params = {
            'response_type': 'code',
            'client_id': config.YANDEX_CLIENT_ID,
            'redirect_uri': redirect_uri,
            'scope': 'direct'
        }

        query_string = urlencode(params)
        auth_url = f"{config.YANDEX_OAUTH_URL}?{query_string}"

        print(f"URL: {auth_url}")

        # Проверяем параметры
        if 'client_id=' in auth_url and config.YANDEX_CLIENT_ID in auth_url:
            print("OK: Client ID присутствует")
        else:
            print("ERROR: Client ID отсутствует!")

if __name__ == "__main__":
    asyncio.run(test_different_redirect_uris())

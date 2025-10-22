#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Медицинский бот с интеграцией Яндекс Wordstat API
Обновленная версия с реальным API доступом
"""

import asyncio
import logging
import os
import sqlite3
import random
import threading
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from urllib.parse import urlencode

import aiohttp
from asyncio_throttle import Throttler
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from telegram.error import BadRequest

import config

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('yandex_wordstat_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class YandexWordstatAPI:
    """Класс для работы с Яндекс Wordstat API"""

    def __init__(self):
        self.access_token = None
        self.session = None
        self.throttler = Throttler(rate_limit=config.API_RATE_LIMIT_PER_SECOND, period=1.0)
        self.daily_requests = 0
        self.last_reset_date = datetime.now().date()
        self._regions_tree_cache: Optional[dict] = None
        self._kbr_region_ids_cache: Optional[List[int]] = None
        self._deepseek_enabled = bool(getattr(config, 'DEEPSEEK_API_KEY', None))

    # ---------------------------
    # Yandex.Direct WordstatReport (JSON-RPC v4)
    # ---------------------------
    async def _direct_request(self, method: str, params: dict) -> Optional[dict]:
        """Выполнить JSON-RPC запрос к Yandex.Direct v4 (WordstatReport)."""
        if not self.session:
            self.session = aiohttp.ClientSession()

        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Client-Login": getattr(config, "YANDEX_DIRECT_CLIENT_LOGIN", ""),
            "Accept-Language": "ru",
            "Content-Type": "application/json; charset=utf-8",
        }

        payload = {
            "method": method,
            "param": params,
            "locale": "ru",
        }

        url = config.YANDEX_DIRECT_API_URL

        try:
            # Direct API не указан в документации Wordstat, оставляем как есть
            self.daily_requests += 1
            async with self.session.post(url, headers=headers, json=payload) as resp:
                text = await resp.text()
                if resp.status != 200:
                    logger.error(f"Direct API HTTP {resp.status}: {text}")
                    return None
                data = json.loads(text)
                if "error" in data:
                    logger.error(f"Direct API error: {data['error']}")
                    return None
                return data.get("data") or data.get("result") or data
        except Exception as e:
            logger.error(f"Ошибка Direct API: {e}")
            return None

    async def create_wordstat_report(self, phrases: List[str], geo_ids: List[int]) -> Optional[int]:
        """Создать новый отчёт Wordstat и вернуть его ID."""
        params = {
            "Phrases": phrases,
            "GeoID": geo_ids,
        }
        data = await self._direct_request("CreateNewWordstatReport", params)
        if data is None:
            return None
        # В v4 JSON-RPC успешный ответ возвращает ID либо числом, либо под ключом ReportID
        report_id = data.get("ReportID") if isinstance(data, dict) else data
        try:
            return int(report_id) if report_id is not None else None
        except Exception:
            return None

    async def get_wordstat_report(self, report_id: int) -> Optional[list]:
        """Получить результат отчёта Wordstat. Может вернуть None, если отчёт не готов."""
        data = await self._direct_request("GetWordstatReport", {"ReportID": report_id})
        return data  # Когда отчёт не готов, API может вернуть None/пусто

    async def delete_wordstat_report(self, report_id: int) -> None:
        try:
            await self._direct_request("DeleteWordstatReport", {"ReportID": report_id})
        except Exception:
            pass
    async def _wordstat_request(self, phrase: str, geo_ids: List[int]) -> Optional[dict]:
        """Выполнить запрос к Yandex Wordstat API."""
        if not self.session:
            self.session = aiohttp.ClientSession()

        headers = {
            "Authorization": f"OAuth {self.access_token}",
            "Accept-Language": "ru",
            "Content-Type": "application/json; charset=utf-8",
        }

        # Правильный формат для Wordstat API
        payload = {
            "Phrase": phrase,
            "GeoID": geo_ids,
        }

        url = config.YANDEX_WORDSTAT_URL

        logger.info(f"Wordstat API запрос для фразы: {phrase}")

        try:
            self.daily_requests += 1
            async with self.session.post(url, headers=headers, json=payload) as resp:
                text = await resp.text()
                if resp.status != 200:
                    logger.error(f"Wordstat API HTTP {resp.status}: {text}")
                    return None
                data = json.loads(text)
                if "error" in data:
                    logger.error(f"Wordstat API error: {data['error']}")
                    return None
                return data
        except Exception as e:
            logger.error(f"Wordstat API исключение: {e}")
            return None

    async def get_real_counts_for_phrases(self, phrases: List[str], geo_ids: List[int]) -> Dict[str, int]:
        """Вернуть реальные показы по фразам через WordstatReport (Direct v4)."""
        results: Dict[str, int] = {p: 0 for p in phrases}
        report_id: Optional[int] = None

        try:
            # Создаём отчёт
            report_id = await self.create_wordstat_report(phrases, geo_ids)
            if report_id is None:
                logger.error("Не удалось создать WordstatReport")
                return results

            # Ждём построение отчёта (максимум ~45 сек)
            for attempt in range(12):
                data = await self.get_wordstat_report(report_id)
                if data:
                    # Формат: список блоков по исходным фразам
                    for block in data:
                        # В SearchedWith/SearchedAlso ищем точные совпадения
                        for item in (block.get("SearchedWith") or []):
                            phrase = item.get("Phrase")
                            shows = item.get("Shows")
                            if phrase in results and isinstance(shows, int):
                                results[phrase] = max(results[phrase], shows)
                        for item in (block.get("SearchedAlso") or []):
                            phrase = item.get("Phrase")
                            shows = item.get("Shows")
                            if phrase in results and isinstance(shows, int):
                                results[phrase] = max(results[phrase], shows)
                    break
                await asyncio.sleep(min(5, 1 + attempt * 0.5))

            return results
        finally:
            if report_id is not None:
                await self.delete_wordstat_report(report_id)

    async def get_authorization_url(self) -> str:
        """Получить URL для авторизации"""
        logger.info(f"Создание URL авторизации с Client ID: {config.YANDEX_CLIENT_ID}")

        # Формируем URL вручную для гарантии правильного формата
        base_url = "https://oauth.yandex.ru/authorize"
        client_id = config.YANDEX_CLIENT_ID
        redirect_uri = config.YANDEX_REDIRECT_URI

        # Кодируем redirect_uri правильно
        from urllib.parse import quote
        encoded_redirect_uri = quote(redirect_uri, safe='')

        # Добавляем дополнительные параметры для обхода капчи
        auth_url = f"{base_url}?response_type=code&client_id={client_id}&redirect_uri={encoded_redirect_uri}&force_confirm=1&state=medical_bot"
        logger.info(f"Создан URL авторизации: {auth_url}")
        return auth_url

    async def exchange_code_for_token(self, authorization_code: str) -> Optional[str]:
        """Обменять код авторизации на access token"""
        logger.info(f"Начинаю обмен кода на токен. Код: {authorization_code[:10]}...")

        if not self.session:
            self.session = aiohttp.ClientSession()

        data = {
            'grant_type': 'authorization_code',
            'code': authorization_code,
            'client_id': config.YANDEX_CLIENT_ID,
            'client_secret': config.YANDEX_CLIENT_SECRET
        }

        # Добавляем правильные заголовки для обхода капчи
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Origin': 'https://oauth.yandex.ru',
            'Referer': 'https://oauth.yandex.ru/',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin'
        }

        logger.info(f"Отправляю запрос на {config.YANDEX_TOKEN_URL} с данными: client_id={config.YANDEX_CLIENT_ID}")

        try:
            async with self.session.post(config.YANDEX_TOKEN_URL, data=data, headers=headers) as response:
                response_text = await response.text()
                logger.info(f"Ответ от Яндекс API: статус {response.status}, текст: {response_text}")

                if response.status == 200:
                    result = await response.json()
                    self.access_token = result.get('access_token')
                    logger.info("✅ Успешно получен access token")
                    return self.access_token
                else:
                    logger.error(f"❌ Ошибка получения token: {response.status} - {response_text}")
                    return None
        except Exception as e:
            logger.error(f"❌ Ошибка при обмене кода на token: {e}")
            return None

    async def _check_rate_limits(self) -> bool:
        """Проверка лимитов API согласно документации"""
        current_date = datetime.now().date()

        # Сброс счетчика в новый день (квота обновляется в полночь по московскому времени)
        if current_date != self.last_reset_date:
            self.daily_requests = 0
            self.last_reset_date = current_date

        # Проверка дневного лимита
        if self.daily_requests >= config.API_RATE_LIMIT_PER_DAY:
            logger.warning(f"⚠️ Достигнут дневной лимит API: {config.API_RATE_LIMIT_PER_DAY}")
            return False

        return True

    def _consume_quota(self, method_name: str) -> bool:
        """Учет квоты для разных методов API согласно документации"""
        # Согласно документации:
        # - /v1/topRequests: 1 единица квоты
        # - /v1/dynamics: 1 единица квоты
        # - /v1/regions: 2 единицы квоты
        # - /v1/getRegionsTree: не расходует квоту
        # - /v1/userInfo: не расходует квоту

        quota_cost = {
            "topRequests": 1,
            "dynamics": 1,
            "regions": 2,
            "getRegionsTree": 0,
            "userInfo": 0
        }

        cost = quota_cost.get(method_name, 1)  # По умолчанию 1 единица

        if cost == 0:
            logger.info(f"Метод {method_name} не расходует квоту")
            return True

        if self.daily_requests + cost > config.API_RATE_LIMIT_PER_DAY:
            logger.warning(f"⚠️ Недостаточно квоты для метода {method_name} (требуется {cost}, доступно {config.API_RATE_LIMIT_PER_DAY - self.daily_requests})")
            return False

        self.daily_requests += cost
        logger.info(f"Использовано квоты для {method_name}: {cost} единиц (всего: {self.daily_requests}/{config.API_RATE_LIMIT_PER_DAY})")
        return True

    async def get_wordstat_data(self, keyword: str, period: str = "month",
                                regions: Optional[List[int]] = None) -> Optional[dict]:
        """Получить данные из Яндекс Wordstat согласно документации API"""
        if not self.access_token:
            logger.error("Нет access token для запроса к API")
            return None

        if not self.session:
            self.session = aiohttp.ClientSession()

        # Проверяем лимиты
        if not await self._check_rate_limits():
            logger.error("Превышены лимиты API")
            return None

        try:
            # Получаем топ запросы согласно документации API
            top_requests_data = await self._get_top_requests(keyword, regions=regions)
            if not top_requests_data:
                return None

            # Получаем динамику за период согласно документации API
            dynamics_data = await self._get_dynamics_windowed(keyword, period, regions or [213])

            # Формируем результат в соответствии с ожидаемой структурой
            result = {
                "keyword": keyword,
                "period": period,
                "totalCount": top_requests_data.get("totalCount", 0),
                "topRequests": top_requests_data.get("topRequests", []),
                "associations": top_requests_data.get("associations", []),
                "dynamics": dynamics_data,
                "source": "yandex_wordstat_api"
            }

            logger.info(f"Получены данные для ключевого слова '{keyword}': {len(result['topRequests'])} топ запросов")
            return result

        except Exception as e:
            logger.error(f"Ошибка при запросе к API: {e}")
            return None

    async def _get_top_requests(self, phrase: str, num_phrases: int = 50,
                                regions: Optional[List[int]] = None,
                                devices: Optional[List[str]] = None) -> Optional[dict]:
        """Получить топ запросы для фразы согласно документации API"""
        url = f"{config.YANDEX_WORDSTAT_URL}/v1/topRequests"

        # Формируем данные согласно документации API
        data = {
            "phrase": phrase,
            "numPhrases": min(num_phrases, 2000),  # Максимум 2000 согласно документации
            "regions": regions if regions is not None else [213],  # Москва по умолчанию
            "devices": devices if devices is not None else ["all"]
        }

        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {self.access_token}"
        }

        logger.info(f"Запрос топ запросов для фразы: {phrase}, регионы: {data['regions']}")

        try:
            # Проверяем и учитываем квоту согласно документации
            if not self._consume_quota("topRequests"):
                return None

            async with self.session.post(url, json=data, headers=headers) as response:
                response_text = await response.text()

                if response.status == 200:
                    result = json.loads(response_text)

                    # Проверяем структуру ответа согласно документации
                    if "topRequests" in result:
                        logger.info(f"Получены топ запросы: {len(result['topRequests'])} записей")
                        logger.info(f"Общее количество запросов: {result.get('totalCount', 0)}")
                        return result
                    else:
                        logger.error(f"Неожиданная структура ответа: {result}")
                        return None
                else:
                    logger.error(f"Ошибка API топ запросов: {response.status} - {response_text}")
                    return None
        except Exception as e:
            logger.error(f"Ошибка при запросе топ запросов: {e}")
            return None

    async def get_total_count(self, phrase: str, regions: Optional[List[int]] = None) -> Optional[int]:
        """Вернуть totalCount для фразы (по последним 30 дням) без лишних запросов."""
        data = await self._get_top_requests(phrase, num_phrases=10, regions=regions)
        if not data:
            return None
        try:
            return int(data.get("totalCount") or 0)
        except Exception:
            return 0

    async def _get_dynamics(self, phrase: str, period: str = "monthly",
                            regions: Optional[List[int]] = None,
                            devices: Optional[List[str]] = None) -> Optional[dict]:
        """Получить динамику запросов согласно документации API"""
        url = f"{config.YANDEX_WORDSTAT_URL}/v1/dynamics"

        # Определяем период и даты согласно документации
        from datetime import datetime, timedelta
        today = datetime.now()

        if period == "daily":
            period_type = "daily"
            # Для daily доступны данные за последние 60 дней
            from_date = (today - timedelta(days=30)).strftime("%Y-%m-%d")
            to_date = (today - timedelta(days=1)).strftime("%Y-%m-%d")  # Вчерашний день
        elif period == "weekly":
            period_type = "weekly"
            # Для weekly доступны данные с 01.01.2018, дата должна быть понедельником
            from_date = (today - timedelta(weeks=12)).strftime("%Y-%m-%d")
            to_date = today.strftime("%Y-%m-%d")
        else:  # monthly
            period_type = "monthly"
            # Для monthly доступны данные с 01.01.2018, дата должна быть первым числом месяца
            from_date = (today - timedelta(days=365)).strftime("%Y-%m-%d")
            to_date = today.strftime("%Y-%m-%d")

        # Формируем данные согласно документации API
        data = {
            "phrase": phrase,
            "period": period_type,
            "fromDate": from_date,
            "toDate": to_date,
            "regions": regions if regions is not None else [213],
            "devices": devices if devices is not None else ["all"]
        }

        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {self.access_token}"
        }

        logger.info(f"Запрос динамики для фразы: {phrase}, период: {period_type}, даты: {from_date} - {to_date}")

        try:
            # Проверяем и учитываем квоту согласно документации
            if not self._consume_quota("dynamics"):
                return None

            async with self.session.post(url, json=data, headers=headers) as response:
                response_text = await response.text()

                if response.status == 200:
                    result = json.loads(response_text)

                    # Проверяем структуру ответа согласно документации
                    if "dynamics" in result:
                        logger.info(f"Получена динамика: {len(result['dynamics'])} записей")
                        return result
                    else:
                        logger.error(f"Неожиданная структура ответа динамики: {result}")
                        return None
                else:
                    logger.error(f"Ошибка API динамики: {response.status} - {response_text}")
                    return None
        except Exception as e:
            logger.error(f"Ошибка при запросе динамики: {e}")
            return None

    async def get_user_info(self) -> Optional[dict]:
        """Получить информацию о пользователе согласно документации API"""
        url = f"{config.YANDEX_WORDSTAT_URL}/v1/userInfo"

        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {self.access_token}"
        }

        logger.info("Запрос информации о пользователе")

        try:
            # Этот метод не расходует квоту на запросы согласно документации
            async with self.session.post(url, headers=headers, json={}) as response:
                response_text = await response.text()

                if response.status == 200:
                    result = json.loads(response_text)

                    # Проверяем структуру ответа согласно документации
                    if "userInfo" in result:
                        user_info = result["userInfo"]
                        logger.info(f"Получена информация о пользователе: {user_info.get('login', 'unknown')}")
                        logger.info(f"Лимит в секунду: {user_info.get('limitPerSecond', 0)}")
                        logger.info(f"Дневной лимит: {user_info.get('dailyLimit', 0)}")
                        logger.info(f"Остаток дневной квоты: {user_info.get('dailyLimitRemaining', 0)}")
                        return result
                    else:
                        logger.error(f"Неожиданная структура ответа userInfo: {result}")
                        return None
                else:
                    logger.error(f"Ошибка API userInfo: {response.status} - {response_text}")
                    return None
        except Exception as e:
            logger.error(f"Ошибка при запросе userInfo: {e}")
            return None

    async def _fetch_regions_tree(self) -> Optional[dict]:
        """Получить дерево регионов согласно документации API (кешируется)"""
        if self._regions_tree_cache is not None:
            return self._regions_tree_cache

        if not self.session:
            self.session = aiohttp.ClientSession()

        url = f"{config.YANDEX_WORDSTAT_URL}/v1/getRegionsTree"
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": f"Bearer {self.access_token}"
        }

        try:
            # Этот метод не расходует квоту на запросы согласно документации
            async with self.session.post(url, headers=headers, json={}) as response:
                response_text = await response.text()

                if response.status == 200:
                    data = json.loads(response_text)
                    self._regions_tree_cache = data
                    logger.info("Получено дерево регионов")
                    return data
                else:
                    logger.error(f"Ошибка получения дерева регионов: {response.status} - {response_text}")
                    return None
        except Exception as e:
            logger.error(f"Ошибка запроса дерева регионов: {e}")
            return None

    def _collect_region_ids(self, node: dict) -> List[int]:
        """Собрать id региона и всех его дочерних регионов"""
        result = []
        region_id = node.get("regionId") or node.get("id")
        if isinstance(region_id, int):
            result.append(region_id)
        for child in node.get("children", []) or node.get("items", []) or []:
            result.extend(self._collect_region_ids(child))
        return result

    def _find_nodes_by_name(self, node: dict, name: str, found: List[dict]):
        node_name = (node.get("name") or node.get("title") or "").strip()
        if node_name.lower() == name.lower():
            found.append(node)
        for child in node.get("children", []) or node.get("items", []) or []:
            self._find_nodes_by_name(child, name, found)

    async def get_kbr_region_ids_excluding_nalchik(self) -> Optional[List[int]]:
        """Вернуть список id регионов для КБР без г. Нальчик (кешируется)"""
        if self._kbr_region_ids_cache is not None:
            return self._kbr_region_ids_cache

        tree = await self._fetch_regions_tree()
        if not tree:
            return None

        # Ищем Кабардино-Балкарскую Республику
        kbr_nodes: List[dict] = []
        if isinstance(tree, dict):
            self._find_nodes_by_name(tree, "Кабардино-Балкарская Республика", kbr_nodes)
        elif isinstance(tree, list):
            for n in tree:
                self._find_nodes_by_name(n, "Кабардино-Балкарская Республика", kbr_nodes)

        if not kbr_nodes:
            logger.error("Регион 'Кабардино-Балкарская Республика' не найден в дереве регионов")
            return None

        # Собираем все дочерние id КБР
        kbr_ids: List[int] = []
        for n in kbr_nodes:
            kbr_ids.extend(self._collect_region_ids(n))

        # Ищем Нальчик и исключаем его и его дочерние регионы
        nal_nodes: List[dict] = []
        for n in kbr_nodes:
            self._find_nodes_by_name(n, "Нальчик", nal_nodes)
        nal_ids: List[int] = []
        for n in nal_nodes:
            nal_ids.extend(self._collect_region_ids(n))

        filtered_ids = [rid for rid in kbr_ids if rid not in set(nal_ids)]
        # Уникальные id
        filtered_ids = list(dict.fromkeys(filtered_ids))
        self._kbr_region_ids_cache = filtered_ids
        logger.info(f"Выбрано {len(filtered_ids)} регионов КБР без Нальчика")
        return filtered_ids

    def _select_period_window(self, period_key: str) -> dict:
        """Подобрать тип агрегации и окно дат для заданного периода"""
        today = datetime.now()
        if period_key == "day":
            return {"type": "daily", "from": (today - timedelta(days=1)).strftime("%Y-%m-%d"), "to": (today - timedelta(days=1)).strftime("%Y-%m-%d")}
        if period_key == "two_weeks":
            return {"type": "daily", "from": (today - timedelta(days=14)).strftime("%Y-%m-%d"), "to": today.strftime("%Y-%m-%d")}
        if period_key == "week":
            return {"type": "daily", "from": (today - timedelta(days=7)).strftime("%Y-%m-%d"), "to": today.strftime("%Y-%m-%d")}
        if period_key == "month":
            return {"type": "daily", "from": (today - timedelta(days=30)).strftime("%Y-%m-%d"), "to": today.strftime("%Y-%m-%d")}
        if period_key == "half_year":
            return {"type": "weekly", "from": (today - timedelta(weeks=26)).strftime("%Y-%m-%d"), "to": today.strftime("%Y-%m-%d")}
        # year
        return {"type": "weekly", "from": (today - timedelta(weeks=52)).strftime("%Y-%m-%d"), "to": today.strftime("%Y-%m-%d")}

    async def _get_dynamics_windowed(self, phrase: str, period_key: str, regions: List[int]) -> Optional[List[dict]]:
        win = self._select_period_window(period_key)
        period_type = win["type"]
        from_date = win["from"]
        to_date = win["to"]

        return await self._get_dynamics(phrase, period=period_type, regions=regions)

    @staticmethod
    def _sum_dynamics_counts(dynamics: Optional[dict]) -> int:
        """Суммировать количество запросов из динамики согласно документации API"""
        if not dynamics:
            return 0

        # Проверяем структуру согласно документации API
        dynamics_array = dynamics.get("dynamics") or []
        total = 0

        for item in dynamics_array:
            try:
                # Согласно документации, поле называется 'count'
                count = item.get("count", 0)
                if isinstance(count, (int, float)):
                    total += int(count)
            except Exception:
                continue

        return total

    async def close(self):
        """Закрытие сессии"""
        if self.session:
            await self.session.close()

    async def get_detailed_phrase_data(self, phrase: str, regions: List[int] = [213]) -> Optional[dict]:
        """Получить детальные данные по конкретной фразе как на сайте Вордстат"""
        try:
            # Получаем топ запросы для фразы
            top_requests_data = await self._get_top_requests(phrase, num_phrases=20, regions=regions)

            if not top_requests_data:
                return None

            # Получаем динамику
            dynamics_data = await self._get_dynamics(phrase, period="monthly", regions=regions)

            return {
                "phrase": phrase,
                "totalCount": top_requests_data.get("totalCount", 0),
                "topRequests": top_requests_data.get("topRequests", []),
                "associations": top_requests_data.get("associations", []),
                "dynamics": dynamics_data.get("dynamics", []) if dynamics_data else [],
                "region": regions[0] if regions else 213
            }

        except Exception as e:
            logger.error(f"Ошибка получения детальных данных для '{phrase}': {e}")
            return None

    async def ai_suggest_phrases(self, region_name: str, max_items: int = 20) -> List[str]:
        """Получить список медицинских жалоб через DeepSeek (f5ai), релевантных региону."""
        if not self._deepseek_enabled:
            return []

        if not self.session:
            self.session = aiohttp.ClientSession()

        headers = {
            "Authorization": f"Bearer {config.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        prompt = (
            "Сформируй список из {n} самых частых пользовательских жалоб (поисковых запросов) по медицинской тематике "
            "для региона '{region}'. Формат вывода — только список, по одному запросу на строку, без нумерации."
        ).format(n=max_items, region=region_name)
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": "Ты эксперт по анализу поисковых запросов."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 512
        }

        try:
            async with self.session.post(config.DEEPSEEK_API_URL, headers=headers, json=payload) as resp:
                text = await resp.text()
                if resp.status != 200:
                    logger.error(f"DeepSeek API HTTP {resp.status}: {text}")
                    return []
                data = json.loads(text)
                content = (data.get('choices') or [{}])[0].get('message', {}).get('content', '')
                lines = [l.strip('- ').strip() for l in content.splitlines() if l.strip()]
                # Фильтруем слишком короткие строки и дубликаты
                uniq = []
                for l in lines:
                    if len(l) < 3:
                        continue
                    if l not in uniq:
                        uniq.append(l)
                return uniq[:max_items]
        except Exception as e:
            logger.error(f"DeepSeek исключение: {e}")
            return []

class MedicalDatabase:
    """База данных для хранения медицинских данных"""

    def __init__(self, db_path: str = "medical_wordstat.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Инициализация базы данных"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS medical_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    specialty TEXT NOT NULL,
                    period TEXT NOT NULL,
                    query TEXT NOT NULL,
                    impressions INTEGER NOT NULL,
                    clicks INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Таблица для хранения токенов пользователей
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_tokens (
                    user_id INTEGER PRIMARY KEY,
                    access_token TEXT NOT NULL,
                    token_type TEXT DEFAULT 'Bearer',
                    expires_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def save_user_token(self, user_id: int, access_token: str, expires_at: Optional[datetime] = None):
        """Сохранение токена пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO user_tokens (user_id, access_token, expires_at)
                VALUES (?, ?, ?)
            """, (user_id, access_token, expires_at))
            conn.commit()

    def get_user_token(self, user_id: int) -> Optional[str]:
        """Получение токена пользователя"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT access_token FROM user_tokens WHERE user_id = ?
            """, (user_id,))
            result = cursor.fetchone()
            return result[0] if result else None

    def clear_all_data(self):
        """Очистка всех данных"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM medical_data")
            conn.commit()

    def save_medical_data(self, specialty: str, period: str, queries: List[Dict]):
        """Сохранение медицинских данных"""
        with sqlite3.connect(self.db_path) as conn:
            for query_data in queries:
                conn.execute("""
                    INSERT INTO medical_data (specialty, period, query, impressions, clicks)
                    VALUES (?, ?, ?, ?, ?)
                """, (specialty, period, query_data["query"],
                     query_data["impressions"], query_data["clicks"]))
            conn.commit()

    def get_medical_data(self, specialty: str, period: str) -> List[Dict]:
        """Получение медицинских данных"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT query, impressions, clicks
                FROM medical_data
                WHERE specialty = ? AND period = ?
                ORDER BY impressions DESC
                LIMIT 10
            """, (specialty, period))

            return [{"query": row[0], "impressions": row[1], "clicks": row[2]}
                   for row in cursor.fetchall()]

class YandexWordstatBot:
    """Основной класс бота"""

    def __init__(self):
        self.api = YandexWordstatAPI()
        self.db = MedicalDatabase()
        self.application = None
        self.auto_update_thread = None

        # Медицинские специальности
        self.specialties = [
            "врач терапевт", "врач кардиолог", "врач невролог",
            "врач хирург", "врач гинеколог", "врач педиатр",
            "врач окулист", "врач лор", "врач дерматолог",
            "врач уролог", "врач эндокринолог", "врач психиатр",
            "врач онколог", "врач гастроэнтеролог", "врач травматолог"
        ]

        # Периоды
        self.periods = {
            "day": "день",
            "two_weeks": "2 недели",
            "week": "неделя",
            "month": "месяц",
            "half_year": "полгода",
            "year": "год"
        }

        self.setup_application()

    def setup_application(self):
        """Настройка приложения"""
        self.application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

        # Обработчики команд
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("auth", self.auth))
        self.application.add_handler(CommandHandler("token", self.token))
        self.application.add_handler(CommandHandler("status", self.status))
        self.application.add_handler(CommandHandler("help", self.help))
        self.application.add_handler(CommandHandler("phrase", self.phrase_detail))
        # Удалили inline-кнопки и callback-и: оставляем только reply-клавиатуру

        # Обработчик текстовых сообщений для кодов авторизации и кнопок
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /start"""
        user = update.effective_user
        logger.info(f"Получена команда /start от пользователя {user.id}")

        # Проверяем авторизацию
        user_token = self.db.get_user_token(user.id)
        is_authorized = user_token is not None

        text_authorized = (
            f"Привет, {user.full_name} 👋\n\n"
            "Я — Медицинская Аналитическая Система с интеграцией Яндекс Wordstat!\n\n"
            "✅ Авторизация пройдена! Можете получать реальные данные.\n\n"
            "Используйте кнопки ниже для выбора периода:"
        )
        text_unauthorized = (
                f"Привет, {user.full_name} 👋\n\n"
                "Я — Медицинская Аналитическая Система с интеграцией Яндекс Wordstat!\n\n"
                "⚠️ Для работы с реальными данными необходимо авторизоваться в Яндекс API.\n\n"
            "Нажмите кнопку '🔐 Авторизация' для начала авторизации."
        )

        if is_authorized:
            self.api.access_token = user_token
            await update.message.reply_text(
                text_authorized,
                reply_markup=self.get_reply_keyboard(is_authorized=True)
            )
        else:
            await update.message.reply_text(
                text_unauthorized,
                reply_markup=self.get_reply_keyboard(is_authorized=False)
            )

    async def auth(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /auth"""
        auth_url = await self.api.get_authorization_url()

        # Кнопки только в reply-клавиатуре
        reply_markup = self.get_reply_keyboard(is_authorized=False)

        auth_text = (
            "🔐 **Авторизация в Яндекс API**\n\n"
            "Для получения доступа к реальным данным Wordstat:\n\n"
            f"1️⃣ Перейдите по ссылке: {auth_url}\n"
            "2️⃣ Авторизуйтесь в Яндекс\n"
            "3️⃣ Скопируйте код авторизации\n"
            "4️⃣ Отправьте код боту как обычное сообщение\n\n"
            "**Пример кода:** `1234567890abcdef`\n\n"
            "💡 **Совет:** Код обычно состоит из букв и цифр длиной 10-20 символов"
        )

        await update.message.reply_text(
            auth_text,
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def token(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /token"""
        if len(context.args) != 1:
            await update.message.reply_text(
                "❌ Неверный формат команды.\n"
                "Используйте: `/token <код_авторизации>`",
                parse_mode='Markdown'
            )
            return

        auth_code = context.args[0]
        await self._process_auth_code(update, auth_code)

    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик текстовых сообщений (для кодов авторизации и кнопок)"""
        text = update.message.text.strip()

        # Обработка кнопок постоянной клавиатуры
        if text == "🔄 Перезапустить бота":
            await self.start(update, context)
            return
        elif text == "📊 Статус":
            await self.status(update, context)
            return
        elif text == "🔐 Авторизация":
            await self.auth(update, context)
            return
        elif text == "❓ Помощь":
            await self.help(update, context)
            return
        elif text == "📊 За месяц":
            # Показываем статистику за месяц
            await self.show_statistics_from_text(update, context)
            return

        # Проверяем, похож ли текст на код авторизации
        if len(text) > 10 and text.isalnum():
            await self._process_auth_code(update, text)

    async def _process_auth_code(self, update: Update, auth_code: str) -> None:
        """Обработка кода авторизации"""
        user = update.effective_user

        # Показываем процесс обработки
        processing_msg = await update.message.reply_text(
            "🔄 **Обрабатываю код авторизации...**\n\n"
            "⏳ Подключаюсь к Яндекс API...\n"
            "🔐 Проверяю код авторизации...",
            parse_mode='Markdown'
        )

        access_token = await self.api.exchange_code_for_token(auth_code)

        if access_token:
            # Сохраняем токен пользователя
            self.db.save_user_token(user.id, access_token)
            self.api.access_token = access_token

            # Обновляем сообщение о успешной авторизации
            await processing_msg.edit_text(
                "✅ **Авторизация успешна!**\n\n"
                "🎉 Поздравляем! Теперь вы можете получать реальные данные из Яндекс Wordstat.\n\n"
                "📊 **Доступные функции:**\n"
                "• Статистика по медицинским запросам\n"
                "• Анализ трендов по регионам\n"
                "• Топ запросов по специальностям\n\n"
                "Выберите период для просмотра статистики:",
                parse_mode='Markdown',
                reply_markup=self.get_reply_keyboard(is_authorized=True)
            )

            # Отправляем обновленную постоянную клавиатуру
            await update.message.reply_text(
                "Используйте кнопки ниже для навигации:",
                reply_markup=self.get_reply_keyboard(is_authorized=True)
            )
        else:
            # Обновляем сообщение об ошибке
            await processing_msg.edit_text(
                "❌ **Ошибка авторизации**\n\n"
                "🚫 Не удалось получить доступ к Яндекс API.\n\n"
                "**Возможные причины:**\n"
                "• Неверный код авторизации\n"
                "• Код устарел (действует 10 минут)\n"
                "• Проблемы с подключением к API\n\n"
                "💡 **Решение:**\n"
                "1. Получите новый код авторизации\n"
                "2. Убедитесь, что код скопирован полностью\n"
                "3. Попробуйте снова\n\n"
                "Используйте кнопку '🔐 Авторизация' для получения новой ссылки.",
                parse_mode='Markdown',
                reply_markup=self.get_reply_keyboard(is_authorized=False)
            )

    async def status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /status"""
        user = update.effective_user
        user_token = self.db.get_user_token(user.id)

        if user_token:
            await update.message.reply_text(
                "✅ Статус авторизации: АВТОРИЗОВАН\n\n"
                f"📊 Использовано запросов сегодня: {self.api.daily_requests}/{config.API_RATE_LIMIT_PER_DAY}\n"
                f"⚡ Лимит в секунду: {config.API_RATE_LIMIT_PER_SECOND}\n"
                f"📅 Дата сброса счетчика: {self.api.last_reset_date}\n\n"
                "Можете получать реальные данные из Яндекс Wordstat!"
            )
        else:
            await update.message.reply_text(
                "❌ Статус авторизации: НЕ АВТОРИЗОВАН\n\n"
                "Для получения доступа к данным используйте команду /auth"
            )

    # callback статус больше не нужен (удалили inline)

    async def phrase_detail(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /phrase для получения детальной информации по фразе"""
        if len(context.args) == 0:
            await update.message.reply_text(
                "❌ Неверный формат команды.\n"
                "Используйте: `/phrase <фраза>`\n\n"
                "**Пример:** `/phrase боль в сердце`",
                parse_mode='Markdown'
            )
            return

        phrase = " ".join(context.args)
        user = update.effective_user

        # Проверяем авторизацию
        user_token = self.db.get_user_token(user.id)
        if not user_token:
            await update.message.reply_text(
                "⚠️ **Для получения реальных данных необходимо авторизоваться.**\n\n"
                "Нажмите кнопку '🔐 Авторизация' для начала авторизации.",
                reply_markup=self.get_reply_keyboard(is_authorized=False),
                parse_mode='Markdown'
            )
            return

        # Устанавливаем токен для API
        self.api.access_token = user_token

        await update.message.reply_text(
            f"🔍 **Получение данных для фразы: \"{phrase}\"**\n\n"
            "📡 Обращаюсь к Яндекс Wordstat API...",
            parse_mode='Markdown'
        )

        try:
            # Получаем детальные данные для Кабардино-Балкарской Республики
            kbr_regions = getattr(config, "YANDEX_KBR_REGION_IDS", [11013, -30])
            detailed_data = await self.api.get_detailed_phrase_data(phrase, regions=kbr_regions)

            if not detailed_data:
                await update.message.reply_text(
                    f"❌ **Не удалось получить данные для фразы \"{phrase}\"**\n\n"
                    "Возможные причины:\n"
                    "• Фраза не найдена в базе Вордстат\n"
                    "• Превышены лимиты API\n"
                    "• Ошибка подключения к API",
                    parse_mode='Markdown'
                )
                return

            # Формируем детальный отчет как на сайте
            total_count = detailed_data.get("totalCount", 0)
            top_requests = detailed_data.get("topRequests", [])[:15]  # Топ 15 как на скриншоте

            header = (
                f"📊 **Детальная статистика по фразе: \"{phrase}\"**\n\n"
                f"📍 Регион: Кабардино-Балкарская Республика (без Нальчика)\n"
                f"📅 Период: последние 30 дней\n"
                f"🔢 **Общее число запросов: {total_count:,}**\n\n"
                "📋 **Топ запросов:**\n\n"
            )

            lines = []
            for idx, item in enumerate(top_requests, 1):
                phrase_text = item.get("phrase", "")
                count = item.get("count", 0)
                lines.append(f"{idx}. {phrase_text} — {count:,} запросов")

            message = header + "\n".join(lines)

            # Добавляем информацию о динамике если есть
            dynamics = detailed_data.get("dynamics", [])
            if dynamics:
                message += f"\n\n📈 **Динамика за последние месяцы:**\n"
                for dyn_item in dynamics[-3:]:  # Последние 3 периода
                    date = dyn_item.get("date", "")
                    count = dyn_item.get("count", 0)
                    message += f"• {date}: {count:,} запросов\n"

            await update.message.reply_text(
                message,
                parse_mode='Markdown'
            )

        except Exception as e:
            logger.error(f"Ошибка при получении детальных данных: {e}")
            await update.message.reply_text(
                f"❌ **Ошибка при получении данных**\n\n"
                f"Детали: {str(e)}",
                parse_mode='Markdown'
            )

    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Обработчик команды /help"""
        help_text = """
🤖 **Медицинская Аналитическая Система**

**Доступные команды:**
• `/start` - Запуск бота
• `/auth` - Авторизация в Яндекс API
• `/token <код>` - Ввод кода авторизации
• `/status` - Проверка статуса авторизации
• `/phrase <фраза>` - Детальная статистика по фразе
• `/help` - Эта справка

**Как использовать:**
1. Используйте `/auth` для получения ссылки авторизации
2. Перейдите по ссылке и авторизуйтесь в Яндекс
3. Скопируйте код и отправьте боту командой `/token <код>`
4. Используйте `/phrase боль в сердце` для детальной статистики
5. Выберите период для просмотра общей статистики

**Примеры команд:**
• `/phrase боль в сердце` - детальная статистика по запросу
• `/phrase болит голова` - статистика по головной боли
• `/phrase кашель у ребенка` - статистика по детскому кашлю

**Данные:**
📊 Статистика по медицинским запросам
🏥 Топ медицинских специальностей
📈 Реальные данные из Яндекс Wordstat API
📍 Регион: Кабардино-Балкарская Республика (без Нальчика)

**Лимиты API:**
⚡ 10 запросов в секунду
📅 1000 запросов в сутки
        """

        # Определяем, откуда пришел запрос
        if update.message:
            await update.message.reply_text(help_text, parse_mode='Markdown')
        elif update.callback_query:
            await update.callback_query.edit_message_text(help_text, parse_mode='Markdown')
        else:
            # Если ни message, ни callback_query не доступны, отправляем новое сообщение
            if hasattr(update, 'effective_chat'):
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=help_text,
                    parse_mode='Markdown'
                )

    # Удалили инлайн клавиатуру окончательно

    def get_reply_keyboard(self, is_authorized: bool = False) -> ReplyKeyboardMarkup:
        """Постоянная клавиатура в поле ввода сообщений"""
        keyboard = [
            [KeyboardButton("📊 За месяц")],
            [KeyboardButton("🔄 Перезапустить бота")]
        ]

        if not is_authorized:
            keyboard.append([KeyboardButton("🔐 Авторизация")])
        else:
            keyboard.append([KeyboardButton("📊 Статус")])

        return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

    # Удалили обработчик callback-кнопок (инлайн UI)

    async def show_statistics(self, query, period: str) -> None:
        """Показать статистику"""
        # Проверяем авторизацию
        user_id = query.from_user.id
        user_token = self.db.get_user_token(user_id)

        if not user_token:
            await query.edit_message_text(
                "⚠️ **Для получения реальных данных необходимо авторизоваться.**\n\n"
                "Нажмите кнопку '🔐 Авторизация' для начала авторизации.",
                reply_markup=self.get_main_keyboard(is_authorized=False),
                parse_mode='Markdown'
            )
            return

        # Устанавливаем токен для API
        self.api.access_token = user_token

        await query.edit_message_text(
            f"🔄 **Получение данных за месяц...**\n\n"
            "Обращаюсь к Яндекс Wordstat API...\n"
            f"📊 Использовано запросов: {self.api.daily_requests}/{config.API_RATE_LIMIT_PER_DAY}",
            reply_markup=self.get_main_keyboard(is_authorized=True),
            parse_mode='Markdown'
        )

        # Регион КБР (11013) с исключением Нальчика (-30)
        kbr_regions = getattr(config, "YANDEX_KBR_REGION_IDS", [11013, -30])

        # Сначала пробуем получить список жалоб через DeepSeek, иначе fallback
        disease_phrases = await self.api.ai_suggest_phrases("Кабардино-Балкарская Республика")
        if not disease_phrases:
            disease_phrases = [
                "болит голова",
                "кашель у ребенка",
                "лечение насморка",
                "боль в горле",
                "температура высокая",
                "живот болит",
                "беременность признаки",
                "цистит симптомы",
                "сыпь на теле",
                "боль в сердце",
            ]

        # Используем реальные данные из API вместо статичных
        try:
            # Показываем процесс загрузки
            await query.edit_message_text(
                f"🔄 **Получение данных за месяц...**\n\n"
                "📡 Создаю отчет в Яндекс Wordstat...\n"
                "⏳ Ожидаю готовности отчета...\n"
                f"📊 Использовано запросов: {self.api.daily_requests}/{config.API_RATE_LIMIT_PER_DAY}",
                reply_markup=self.get_main_keyboard(is_authorized=True),
                parse_mode='Markdown'
            )

            # Получаем реальные данные из API для медицинских запросов
            medical_phrases = [
                "боль в сердце",
                "болит голова",
                "кашель у ребенка",
                "лечение насморка",
                "боль в горле",
                "температура высокая",
                "живот болит",
                "беременность признаки",
                "цистит симптомы",
                "сыпь на теле"
            ]

            # Получаем реальные данные для каждого запроса
            real_data = {}
            for phrase in medical_phrases:
                try:
                    # Получаем данные через API для Кабардино-Балкарской Республики
                    kbr_regions = getattr(config, "YANDEX_KBR_REGION_IDS", [11013, -30])
                    api_data = await self.api.get_wordstat_data(phrase, period="month", regions=kbr_regions)

                    if api_data and api_data.get("totalCount"):
                        real_data[phrase] = api_data["totalCount"]
                        logger.info(f"Получены реальные данные для '{phrase}': {api_data['totalCount']} запросов")
                    else:
                        # Больше никаких случайных значений: показываем 0 и логируем
                        real_data[phrase] = 0
                        logger.warning(f"API не вернул данные для '{phrase}', устанавливаю 0")

                    # Небольшая пауза между запросами
                    await asyncio.sleep(0.5)

                except Exception as e:
                    logger.error(f"Ошибка получения данных для '{phrase}': {e}")
                    real_data[phrase] = 0

            # Преобразуем в список для аккуратного вывода
            medical_statistics = [
                {"phrase": phrase, "count": real_data.get(phrase, 0)} for phrase in medical_phrases
            ]
            medical_statistics.sort(key=lambda x: x['count'], reverse=True)

            # Профиль врача для каждой фразы с эмодзи
            disease_to_specialty = {
                "живот болит": "🩺 Врач-терапевт",
                "болит голова": "🧠 Врач-невролог",
                "температура высокая": "🌡️ Врач-терапевт",
                "боль в горле": "👂 Врач-лор",
                "кашель у ребенка": "👶 Врач-педиатр",
                "боль в сердце": "❤️ Врач-кардиолог",
                "сыпь на теле": "🔬 Врач-дерматолог",
                "беременность признаки": "👩 Врач-гинеколог",
                "лечение насморка": "👃 Врач-лор",
                "цистит симптомы": "🚽 Врач-уролог",
            }

            # Формируем сообщение с реальными данными
            header = (
                f"📊 **Статистика за месяц**\n\n"
                "📍 Регион: Кабардино-Балкарская Республика (без Нальчика)\n"
                "🩺 Топ-10 запросов по заболеваниям\n"
                "📅 Данные получены из Яндекс Wordstat API\n\n"
            )

            lines = []
            for idx, item in enumerate(medical_statistics[:10], 1):
                phrase_text = item['phrase']
                count = item['count']
                specialty = disease_to_specialty.get(phrase_text, "🩺 Врач-терапевт")
                lines.append(f"{idx}. <b>{specialty}</b>\n   💬 {phrase_text} - {count:,} запросов\n")

            message = header + "\n".join(lines)

            await query.edit_message_text(
                message,
                reply_markup=self.get_main_keyboard(is_authorized=True),
                parse_mode='HTML'
            )

        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            await query.edit_message_text(
                f"❌ **Ошибка при получении данных**\n\n"
                f"Детали: {str(e)}\n\n"
                "Попробуйте позже или обратитесь к администратору.",
                reply_markup=self.get_main_keyboard(is_authorized=True),
                parse_mode='Markdown'
            )

    async def show_statistics_from_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Показать статистику из текстового сообщения"""
        # Проверяем авторизацию
        user_id = update.message.from_user.id
        user_token = self.db.get_user_token(user_id)

        if not user_token:
            await update.message.reply_text(
                "⚠️ **Для получения реальных данных необходимо авторизоваться.**\n\n"
                "Нажмите кнопку '🔐 Авторизация' для начала авторизации.",
                reply_markup=self.get_main_keyboard(is_authorized=False),
                parse_mode='Markdown'
            )
            return

        # Устанавливаем токен для API
        self.api.access_token = user_token

        # Используем реальные данные из API вместо статичных
        try:
            # Показываем процесс загрузки
            await update.message.reply_text(
                f"🔄 **Получение данных за месяц...**\n\n"
                "📡 Создаю отчет в Яндекс Wordstat...\n"
                "⏳ Ожидаю готовности отчета...\n"
                f"📊 Использовано запросов: {self.api.daily_requests}/{config.API_RATE_LIMIT_PER_DAY}",
                reply_markup=self.get_reply_keyboard(is_authorized=True),
                parse_mode='Markdown'
            )

            # Получаем реальные данные из API для медицинских запросов
            medical_phrases = [
                "боль в сердце",
                "болит голова",
                "кашель у ребенка",
                "лечение насморка",
                "боль в горле",
                "температура высокая",
                "живот болит",
                "беременность признаки",
                "цистит симптомы",
                "сыпь на теле"
            ]

            # Получаем реальные данные для каждого запроса
            real_data = {}
            for phrase in medical_phrases:
                try:
                    # Получаем данные через API для Кабардино-Балкарской Республики
                    kbr_regions = getattr(config, "YANDEX_KBR_REGION_IDS", [11013, -30])
                    api_data = await self.api.get_wordstat_data(phrase, period="month", regions=kbr_regions)

                    if api_data and api_data.get("totalCount"):
                        real_data[phrase] = api_data["totalCount"]
                        logger.info(f"Получены реальные данные для '{phrase}': {api_data['totalCount']} запросов")
                    else:
                        real_data[phrase] = 0
                        logger.warning(f"API не вернул данные для '{phrase}', устанавливаю 0")

                    # Небольшая пауза между запросами
                    await asyncio.sleep(0.5)

                except Exception as e:
                    logger.error(f"Ошибка получения данных для '{phrase}': {e}")
                    real_data[phrase] = 0

            # Преобразуем в список для аккуратного вывода
            medical_statistics = [
                {"phrase": phrase, "count": real_data.get(phrase, 0)} for phrase in medical_phrases
            ]
            medical_statistics.sort(key=lambda x: x['count'], reverse=True)

            # Профиль врача для каждой фразы с эмодзи
            disease_to_specialty = {
                "живот болит": "🩺 Врач-терапевт",
                "болит голова": "🧠 Врач-невролог",
                "температура высокая": "🌡️ Врач-терапевт",
                "боль в горле": "👂 Врач-лор",
                "кашель у ребенка": "👶 Врач-педиатр",
                "боль в сердце": "❤️ Врач-кардиолог",
                "сыпь на теле": "🔬 Врач-дерматолог",
                "беременность признаки": "👩 Врач-гинеколог",
                "лечение насморка": "👃 Врач-лор",
                "цистит симптомы": "🚽 Врач-уролог",
            }

            # Формируем сообщение с реальными данными
            header = (
                f"📊 **Статистика за месяц**\n\n"
                "📍 Регион: Кабардино-Балкарская Республика (без Нальчика)\n"
                "🩺 Топ-10 запросов по заболеваниям\n"
                "📅 Данные получены из Яндекс Wordstat API\n\n"
            )

            lines = []
            for idx, item in enumerate(medical_statistics[:10], 1):
                phrase_text = item['phrase']
                count = item['count']
                specialty = disease_to_specialty.get(phrase_text, "🩺 Врач-терапевт")
                lines.append(f"{idx}. <b>{specialty}</b>\n   💬 {phrase_text} - {count:,} запросов\n")

            message = header + "\n".join(lines)

            await update.message.reply_text(
                message,
                reply_markup=self.get_reply_keyboard(is_authorized=True),
                parse_mode='HTML'
            )

        except Exception as e:
            logger.error(f"Ошибка при получении статистики: {e}")
            await update.message.reply_text(
                f"❌ **Ошибка при получении данных**\n\n"
                f"Детали: {str(e)}\n\n"
                "Попробуйте позже или обратитесь к администратору.",
                reply_markup=self.get_reply_keyboard(is_authorized=True),
                parse_mode='Markdown'
            )

    async def get_real_wordstat_data(self, period: str) -> Optional[str]:
        """Получить реальные данные из Wordstat согласно документации API"""
        try:
            # Очищаем старые данные
            self.db.clear_all_data()

            all_queries = []

            # Получаем данные для каждой специальности (ограничиваем количество для соблюдения лимитов)
            specialties_to_check = self.specialties[:5]  # Только топ 5 специальностей

            for specialty in specialties_to_check:
                wordstat_data = await self.api.get_wordstat_data(specialty, period=period)

                if wordstat_data and wordstat_data.get("topRequests"):
                    # Преобразуем данные из новой структуры API в старый формат для совместимости
                    queries = []
                    for item in wordstat_data["topRequests"][:3]:  # Топ 3 запроса
                        queries.append({
                            "query": item.get("phrase", ""),
                            "impressions": item.get("count", 0),
                            "clicks": 0  # API не предоставляет данные о кликах
                        })

                    # Сохраняем в базу
                    self.db.save_medical_data(specialty, period, queries)

                    # Добавляем к общему списку
                    for query_data in queries:
                        all_queries.append({
                            "specialty": specialty,
                            "query": query_data["query"],
                            "impressions": query_data["impressions"],
                            "clicks": query_data["clicks"]
                        })

                # Небольшая пауза между запросами для соблюдения лимитов
                await asyncio.sleep(0.1)

            if not all_queries:
                return None

            # Формируем отчет
            return self.format_statistics_report(period, all_queries)

        except Exception as e:
            logger.error(f"❌ Ошибка получения данных Wordstat: {e}")
            return None

    def format_statistics_report(self, period: str, queries: List[Dict]) -> str:
        """Форматирование отчета статистики"""
        period_name = self.periods.get(period, period)
        current_date = datetime.now().strftime("%d.%m.%Y")

        # Группируем по специальностям
        specialties_data = {}
        for query in queries:
            specialty = query["specialty"]
            if specialty not in specialties_data:
                specialties_data[specialty] = []
            specialties_data[specialty].append(query)

        # Сортируем специальности по общему количеству показов
        sorted_specialties = sorted(
            specialties_data.items(),
            key=lambda x: sum(q["impressions"] for q in x[1]),
            reverse=True
        )

        report = f"""📊 **Медицинская Аналитика**
📍 Регион: Кабардино-Балкарская Республика
📅 Период: {period_name}
📆 Дата: {current_date}

🏥 **Топ врачей стационаров:**

"""

        for i, (specialty, specialty_queries) in enumerate(sorted_specialties[:10], 1):
            total_impressions = sum(q["impressions"] for q in specialty_queries)

            report += f"**{i}. {specialty}**\n"
            report += f"   👁️ {total_impressions:,} показов\n"
            report += f"   🔍 Топ запросы:\n"

            for j, query in enumerate(specialty_queries[:3], 1):
                report += f"      {j}. {query['query']} ({query['impressions']:,} показов)\n"

            report += "\n"

        # Добавляем топ запросы по болезням
        disease_queries = [q for q in queries if any(disease in q["query"].lower()
                          for disease in ["болит", "боль", "температура", "кашель", "сыпь"])]

        if disease_queries:
            disease_queries.sort(key=lambda x: x["impressions"], reverse=True)

            report += "🩺 **Топ запросы по заболеваниям:**\n\n"
            for i, query in enumerate(disease_queries[:5], 1):
                report += f"**{i}. {query['query']}** ({query['impressions']:,} показов)\n"

        report += f"\n📅 Отчет сформирован: {current_date}\n"
        report += f"✅ Данные получены из Яндекс Wordstat API\n"
        report += f"📊 Использовано запросов: {self.api.daily_requests}/{config.API_RATE_LIMIT_PER_DAY}"

        return report

    def start_auto_update(self):
        """Запуск автоматического обновления"""
        def auto_update_loop():
            while True:
                try:
                    # Проверяем каждые 6 часов
                    time.sleep(21600)  # 6 часов
                    today = datetime.now().date()
                    current_week = today.isocalendar()[1]

                    # Проверяем, нужно ли обновить данные (каждые 2 недели)
                    # Сохраняем последнюю неделю обновления в файл
                    last_update_file = "/opt/yandex-bot/last_update_week.txt"
                    try:
                        with open(last_update_file, 'r') as f:
                            last_update_week = int(f.read().strip())
                    except (FileNotFoundError, ValueError):
                        last_update_week = 0

                    # Обновляем каждые 2 недели
                    if current_week - last_update_week >= 2:
                        logger.info(f"Плановая двухнедельная выборка топ-ключевых по болезням (КБР). Неделя {current_week}")
                        try:
                            asyncio.run(self.collect_biweekly_disease_top())
                            # Сохраняем номер недели последнего обновления
                            with open(last_update_file, 'w') as f:
                                f.write(str(current_week))
                        except RuntimeError:
                            # Если уже есть event loop (при тестах) — выполняем через текущий
                            loop = asyncio.get_event_loop()
                            loop.create_task(self.collect_biweekly_disease_top())
                            with open(last_update_file, 'w') as f:
                                f.write(str(current_week))
                except Exception as e:
                    logger.error(f"Ошибка автообновления: {e}")

        self.auto_update_thread = threading.Thread(target=auto_update_loop, daemon=True)
        self.auto_update_thread.start()
        logger.info("Автоматическое обновление данных запущено (каждые 6 часов, ротация каждые 2 недели)")

    async def cleanup(self):
        """Очистка ресурсов"""
        await self.api.close()

    async def collect_biweekly_disease_top(self):
        """Сбор топа фраз по болезням раз в две недели и отправка отчёта в чат."""
        kbr_regions = getattr(config, "YANDEX_KBR_REGION_IDS", [11013, -30])

        # Расширенная карта фраз с ротацией каждые 2 недели
        disease_phrases_sets = [
            # Набор 1 (недели 1-2)
            {
                "живот болит": "🩺 Врач-терапевт",
                "болит голова": "🧠 Врач-невролог",
                "температура высокая": "🌡️ Врач-терапевт",
                "боль в горле": "👂 Врач-лор",
                "кашель у ребенка": "👶 Врач-педиатр",
                "боль в сердце": "❤️ Врач-кардиолог",
                "сыпь на теле": "🔬 Врач-дерматолог",
                "беременность признаки": "👩 Врач-гинеколог",
                "лечение насморка": "👃 Врач-лор",
                "цистит симптомы": "🚽 Врач-уролог",
            },
            # Набор 2 (недели 3-4)
            {
                "диарея лечение": "🩺 Врач-терапевт",
                "мигрень симптомы": "🧠 Врач-невролог",
                "ангина признаки": "👂 Врач-лор",
                "пневмония симптомы": "🫁 Врач-пульмонолог",
                "аритмия сердца": "❤️ Врач-кардиолог",
                "экзема лечение": "🔬 Врач-дерматолог",
                "менструация задержка": "👩 Врач-гинеколог",
                "гайморит симптомы": "👃 Врач-лор",
                "простатит признаки": "🚽 Врач-уролог",
                "диабет симптомы": "💉 Врач-эндокринолог",
            },
            # Набор 3 (недели 5-6)
            {
                "язва желудка": "🩺 Врач-гастроэнтеролог",
                "инсульт признаки": "🧠 Врач-невролог",
                "отит лечение": "👂 Врач-лор",
                "бронхит симптомы": "🫁 Врач-пульмонолог",
                "инфаркт признаки": "❤️ Врач-кардиолог",
                "псориаз лечение": "🔬 Врач-дерматолог",
                "климакс симптомы": "👩 Врач-гинеколог",
                "синусит лечение": "👃 Врач-лор",
                "пиелонефрит симптомы": "🚽 Врач-уролог",
                "щитовидка симптомы": "💉 Врач-эндокринолог",
            },
            # Набор 4 (недели 7-8)
            {
                "гастрит лечение": "🩺 Врач-гастроэнтеролог",
                "эпилепсия симптомы": "🧠 Врач-невролог",
                "ларингит лечение": "👂 Врач-лор",
                "астма симптомы": "🫁 Врач-пульмонолог",
                "гипертония лечение": "❤️ Врач-кардиолог",
                "акне лечение": "🔬 Врач-дерматолог",
                "миома симптомы": "👩 Врач-гинеколог",
                "ринит лечение": "👃 Врач-лор",
                "мочекаменная болезнь": "🚽 Врач-уролог",
                "ожирение лечение": "💉 Врач-эндокринолог",
            }
        ]

        # Определяем текущий набор на основе недели года
        current_week = datetime.now().isocalendar()[1]
        set_index = (current_week - 1) // 2 % len(disease_phrases_sets)
        disease_to_specialty = disease_phrases_sets[set_index]

        # Считаем totalCount для каждой фразы
        results: List[tuple[str, int, str]] = []  # (phrase, count, specialty)
        for phrase, specialty in disease_to_specialty.items():
            try:
                count = await self.api.get_total_count(phrase, regions=kbr_regions)
                count = int(count or 0)
            except Exception:
                count = 0
            results.append((phrase, count, specialty))
            await asyncio.sleep(0.2)

        # Сортировка по убыванию
        results.sort(key=lambda x: x[1], reverse=True)

        # Формируем отчёт в целевом формате
        lines = []
        for idx, (phrase, count, specialty) in enumerate(results[:10], 1):
            lines.append(f"{idx}. <b>{specialty}</b>\n   💬 {phrase} - {count:,} запросов\n")

        d1 = (datetime.now().date() - timedelta(days=30)).strftime("%d.%m.%Y")
        d2 = datetime.now().date().strftime("%d.%m.%Y")
        header = (
            "📊 <b>Топ-10 болезненных запросов (КБР, без Нальчика)</b>\n"
            f"📅 Период: {d1} – {d2}\n\n"
        )
        message = header + "\n".join(lines)

        try:
            # Отправляем в указанный чат
            app = self.application
            await app.bot.send_message(chat_id=config.TELEGRAM_CHAT_ID, text=message, parse_mode='HTML')
        except Exception as e:
            logger.error(f"Не удалось отправить би-викли отчёт: {e}")

    def run(self):
        """Запуск бота"""
        logger.info("🚀 Запуск бота с интеграцией Яндекс Wordstat API")
        self.start_auto_update()

        try:
            self.application.run_polling()
        except KeyboardInterrupt:
            logger.info("🛑 Остановка бота...")
        finally:
            # Очистка ресурсов
            asyncio.run(self.cleanup())

if __name__ == "__main__":
    bot = YandexWordstatBot()
    bot.run()

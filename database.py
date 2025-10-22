import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import config
import logging

logger = logging.getLogger(__name__)

class WordstatDatabase:
    def __init__(self, db_path: str = config.DATABASE_PATH):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Создает таблицы в базе данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Таблица для хранения статистики по ключевым словам
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS keyword_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                impressions INTEGER,
                clicks INTEGER,
                ctr REAL,
                avg_position REAL,
                date_collected TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                region TEXT DEFAULT 'all'
            )
        ''')

        # Таблица для хранения истории запросов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS query_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                query_text TEXT,
                impressions INTEGER,
                clicks INTEGER,
                ctr REAL,
                date_collected TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        # Таблица для хранения токенов пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_tokens (
                user_id INTEGER PRIMARY KEY,
                access_token TEXT NOT NULL,
                token_type TEXT DEFAULT 'Bearer',
                expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.commit()
        conn.close()

    def save_user_token(self, user_id: int, access_token: str, expires_at: Optional[datetime] = None):
        """Сохранение токена пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO user_tokens (user_id, access_token, expires_at)
            VALUES (?, ?, ?)
        ''', (user_id, access_token, expires_at))

        conn.commit()
        conn.close()
        logger.info(f"Токен сохранен для пользователя {user_id}")

    def get_user_token(self, user_id: int) -> Optional[str]:
        """Получение токена пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT access_token FROM user_tokens WHERE user_id = ?
        ''', (user_id,))

        result = cursor.fetchone()
        conn.close()

        return result[0] if result else None

    def delete_user_token(self, user_id: int):
        """Удаление токена пользователя"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            DELETE FROM user_tokens WHERE user_id = ?
        ''', (user_id,))

        conn.commit()
        conn.close()
        logger.info(f"Токен удален для пользователя {user_id}")

    def save_keyword_stats(self, keyword: str, stats: Dict, region: str = 'all'):
        """Сохраняет статистику по ключевому слову"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO keyword_stats
            (keyword, impressions, clicks, ctr, avg_position, region)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            keyword,
            stats.get('impressions', 0),
            stats.get('clicks', 0),
            stats.get('ctr', 0.0),
            stats.get('avg_position', 0.0),
            region
        ))

        conn.commit()
        conn.close()

    def save_query_history(self, keyword: str, queries: List[Dict]):
        """Сохраняет историю запросов"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for query in queries:
            cursor.execute('''
                INSERT INTO query_history
                (keyword, query_text, impressions, clicks, ctr)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                keyword,
                query.get('text', ''),
                query.get('impressions', 0),
                query.get('clicks', 0),
                query.get('ctr', 0.0)
            ))

        conn.commit()
        conn.close()

    def get_stats_by_period(self, period: str) -> pd.DataFrame:
        """Получает статистику за указанный период"""
        conn = sqlite3.connect(self.db_path)

        # Определяем дату начала периода
        now = datetime.now()
        if period == 'week':
            start_date = now - timedelta(days=7)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        elif period == 'quarter':
            start_date = now - timedelta(days=90)
        elif period == 'half_year':
            start_date = now - timedelta(days=180)
        elif period == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = now - timedelta(days=7)

        query = '''
            SELECT keyword,
                   SUM(impressions) as total_impressions,
                   SUM(clicks) as total_clicks,
                   AVG(ctr) as avg_ctr,
                   AVG(avg_position) as avg_position,
                   COUNT(*) as data_points
            FROM keyword_stats
            WHERE date_collected >= ?
            GROUP BY keyword
            ORDER BY total_impressions DESC
        '''

        df = pd.read_sql_query(query, conn, params=[start_date])
        conn.close()

        return df

    def get_real_stats_by_period(self, period: str) -> pd.DataFrame:
        """Получает РЕАЛЬНУЮ статистику за указанный период"""
        conn = sqlite3.connect(self.db_path)

        # Определяем дату начала периода
        now = datetime.now()
        if period == 'day':
            start_date = now - timedelta(days=1)
        elif period == 'week':
            start_date = now - timedelta(days=7)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        elif period == 'quarter':
            start_date = now - timedelta(days=90)
        elif period == 'half_year':
            start_date = now - timedelta(days=180)
        elif period == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = now - timedelta(days=7)

        query = '''
            SELECT keyword,
                   SUM(impressions) as total_impressions,
                   SUM(clicks) as total_clicks,
                   AVG(ctr) as avg_ctr,
                   AVG(avg_position) as avg_position,
                   COUNT(*) as data_points
            FROM keyword_stats
            WHERE date_collected >= ?
            GROUP BY keyword
            ORDER BY total_impressions DESC
        '''

        df = pd.read_sql_query(query, conn, params=[start_date])
        conn.close()

        return df

    def get_top_queries(self, period: str = 'week', limit: int = 10) -> pd.DataFrame:
        """Получает топ запросов за период"""
        conn = sqlite3.connect(self.db_path)

        now = datetime.now()
        if period == 'week':
            start_date = now - timedelta(days=7)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        elif period == 'quarter':
            start_date = now - timedelta(days=90)
        elif period == 'half_year':
            start_date = now - timedelta(days=180)
        elif period == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = now - timedelta(days=7)

        query = '''
            SELECT query_text,
                   SUM(impressions) as total_impressions,
                   SUM(clicks) as total_clicks,
                   AVG(ctr) as avg_ctr
            FROM query_history
            WHERE date_collected >= ?
            GROUP BY query_text
            ORDER BY total_impressions DESC
            LIMIT ?
        '''

        df = pd.read_sql_query(query, conn, params=[start_date, limit])
        conn.close()

        return df

    def get_keyword_trend(self, keyword: str, period: str = 'month') -> pd.DataFrame:
        """Получает тренд по ключевому слову"""
        conn = sqlite3.connect(self.db_path)

        now = datetime.now()
        if period == 'week':
            start_date = now - timedelta(days=7)
        elif period == 'month':
            start_date = now - timedelta(days=30)
        elif period == 'quarter':
            start_date = now - timedelta(days=90)
        elif period == 'half_year':
            start_date = now - timedelta(days=180)
        elif period == 'year':
            start_date = now - timedelta(days=365)
        else:
            start_date = now - timedelta(days=7)

        query = '''
            SELECT date_collected,
                   impressions,
                   clicks,
                   ctr,
                   avg_position
            FROM keyword_stats
            WHERE keyword = ? AND date_collected >= ?
            ORDER BY date_collected
        '''

        df = pd.read_sql_query(query, conn, params=[keyword, start_date])
        conn.close()

        return df

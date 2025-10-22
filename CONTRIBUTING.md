# Contributing to Yandex Wordstat Bot

Спасибо за интерес к участию в разработке проекта! 🎉

## 🚀 Быстрый старт

1. **Fork** репозитория
2. **Clone** ваш fork:
   ```bash
   git clone https://github.com/yourusername/yandex-wordstat-bot.git
   cd yandex-wordstat-bot
   ```
3. **Создайте branch** для ваших изменений:
   ```bash
   git checkout -b feature/amazing-feature
   ```

## 🛠️ Настройка окружения разработки

### 1. Установка зависимостей

```bash
# Создание виртуального окружения
python -m venv venv

# Активация окружения
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Установка зависимостей
pip install -r requirements.txt
```

### 2. Настройка переменных окружения

```bash
# Копирование примера
cp env.example .env

# Редактирование файла
nano .env  # или любой другой редактор
```

### 3. Запуск тестов

```bash
# Запуск всех тестов
pytest

# Запуск с покрытием
pytest --cov=. --cov-report=html

# Просмотр отчета о покрытии
open htmlcov/index.html  # Mac
xdg-open htmlcov/index.html  # Linux
```

## 📝 Стандарты кода

### Стиль кода

Мы используем **Black** для форматирования кода:

```bash
# Проверка форматирования
black --check .

# Автоматическое форматирование
black .
```

### Линтинг

Мы используем **flake8** для проверки стиля:

```bash
# Запуск линтера
flake8 .
```

### Типизация

По возможности используйте type hints:

```python
from typing import List, Dict, Optional

def process_data(data: List[Dict[str, str]]) -> Optional[str]:
    """Обработка данных с типизацией."""
    if not data:
        return None
    return "processed"
```

## 🧪 Тестирование

### Структура тестов

```
tests/
├── test_api.py          # Тесты API
├── test_bot.py          # Тесты бота
├── test_database.py     # Тесты базы данных
└── conftest.py         # Конфигурация pytest
```

### Написание тестов

```python
import pytest
from unittest.mock import Mock, patch

def test_api_connection():
    """Тест подключения к API."""
    # Arrange
    api = YandexWordstatAPI()

    # Act
    result = api.get_authorization_url()

    # Assert
    assert result.startswith("https://oauth.yandex.ru/authorize")
```

### Мокирование

```python
@patch('aiohttp.ClientSession.post')
async def test_api_request(mock_post):
    """Тест API запроса с моком."""
    mock_post.return_value.__aenter__.return_value.status = 200
    mock_post.return_value.__aenter__.return_value.json.return_value = {"data": "test"}

    api = YandexWordstatAPI()
    result = await api.get_wordstat_data("test")

    assert result is not None
```

## 📋 Процесс контрибуции

### 1. Планирование

- Проверьте существующие [Issues](https://github.com/yourusername/yandex-wordstat-bot/issues)
- Создайте новый issue для обсуждения больших изменений
- Убедитесь, что ваше изменение соответствует целям проекта

### 2. Разработка

- Следуйте стандартам кода
- Пишите тесты для новых функций
- Обновляйте документацию при необходимости
- Делайте небольшие, логические коммиты

### 3. Коммиты

Используйте понятные сообщения коммитов:

```bash
# Хорошо
git commit -m "feat: add new API endpoint for phrase analysis"
git commit -m "fix: resolve authentication token expiration issue"
git commit -m "docs: update README with Docker instructions"

# Плохо
git commit -m "fix"
git commit -m "update"
git commit -m "changes"
```

### 4. Pull Request

При создании PR включите:

- **Описание** изменений
- **Ссылки** на связанные issues
- **Скриншоты** (если применимо)
- **Чек-лист** выполненных задач

```markdown
## Описание

Добавлена новая функция для анализа фраз через Яндекс Wordstat API.

## Изменения

- Добавлен метод `get_detailed_phrase_data()`
- Обновлены тесты
- Добавлена документация

## Связанные Issues

Closes #123

## Чек-лист

- [ ] Код соответствует стандартам проекта
- [ ] Добавлены тесты
- [ ] Обновлена документация
- [ ] Все тесты проходят
```

## 🐛 Сообщение об ошибках

При создании issue включите:

1. **Описание** проблемы
2. **Шаги** для воспроизведения
3. **Ожидаемое** поведение
4. **Фактическое** поведение
5. **Окружение** (OS, Python версия, etc.)
6. **Логи** (если применимо)

## 💡 Предложения улучшений

Мы приветствуем предложения по улучшению:

- Новые функции
- Улучшения производительности
- Улучшения UX/UI
- Оптимизация кода

## 📚 Документация

### Обновление README

При добавлении новых функций обновляйте:

- Список возможностей
- Инструкции по установке
- Примеры использования
- API документацию

### Комментарии в коде

```python
def complex_function(param1: str, param2: int) -> Dict[str, Any]:
    """
    Сложная функция для обработки данных.

    Args:
        param1: Строковый параметр с описанием
        param2: Числовой параметр с описанием

    Returns:
        Словарь с результатами обработки

    Raises:
        ValueError: Если параметры некорректны

    Example:
        >>> result = complex_function("test", 42)
        >>> print(result["status"])
        "success"
    """
    # Реализация функции
    pass
```

## 🏷️ Версионирование

Мы следуем [Semantic Versioning](https://semver.org/):

- **MAJOR**: Несовместимые изменения API
- **MINOR**: Новая функциональность (обратно совместимая)
- **PATCH**: Исправления ошибок (обратно совместимые)

## 📞 Получение помощи

Если у вас есть вопросы:

- 📧 **Email**: dev@yourdomain.com
- 💬 **Telegram**: [@yourusername](https://t.me/yourusername)
- 🐛 **Issues**: [GitHub Issues](https://github.com/yourusername/yandex-wordstat-bot/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/yandex-wordstat-bot/discussions)

## 🎉 Спасибо!

Спасибо за ваш вклад в проект! Каждый PR, issue и предложение делают проект лучше. 🙏

---

**Happy coding!** 🚀

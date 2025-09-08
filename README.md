# Strategy Bot

Telegram бот для создания персональных стратегий развития через анкетирование с интеллектуальным анализом ответов.

## Особенности

- 📝 Интерактивная анкета из 13 вопросов с изображениями
- 🎤 Поддержка голосовых сообщений (Whisper API)
- 🤖 ИИ-анализ ответов (OpenAI GPT-4o-mini)
- 🗺️ Генерация mindmap на основе ответов
- 📋 Создание персональных PDF/HTML отчетов
- 🔄 Система fallback для надежности
- 🔐 Поддержка прокси для OpenAI API

## Архитектура

- **Telegram Bot API** - основной интерфейс
- **PostgreSQL** - хранение пользователей и ответов
- **OpenAI API** - анализ ответов и транскрипция голоса
- **Jinja2** - шаблоны для HTML/PDF отчетов
- **Matplotlib** - генерация mindmap визуализации

## Быстрый запуск с Docker

### 1. Клонирование репозитория
```bash
git clone https://github.com/yourusername/strategy-bot.git
cd strategy-bot
```

### 2. Настройка переменных окружения
Скопируйте `docker-compose.yml` и отредактируйте переменные:

```yaml
environment:
  - TELEGRAM_BOT_TOKEN=your_bot_token_here
  - OPENAI_API_KEY=your_openai_key_here
  - GROUP_CHAT_ID=your_group_chat_id_here
  - PROXY_URL=http://user:pass@proxy:port  # опционально
```

### 3. Запуск
```bash
docker-compose up -d
```

## Локальная разработка

### Требования
- Python 3.11+
- PostgreSQL
- wkhtmltopdf (для PDF генерации)

### Установка
```bash
# Клонирование
git clone https://github.com/yourusername/strategy-bot.git
cd strategy-bot

# Виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Зависимости
pip install -r requirements.txt

# База данных
createdb strategy_bot
alembic upgrade head
```

### Настройка
Создайте файл `constants.py`:

```python
# Telegram Bot
TELEGRAM_BOT_TOKEN = "your_bot_token"
GROUP_CHAT_ID = "your_group_chat_id"

# OpenAI API
OPENAI_API_KEY = "your_openai_key"

# Database
DATABASE_URL = "postgresql://user:pass@localhost/strategy_bot"
```

### Запуск
```bash
python bot.py
```

## Структура проекта

```
strategy_bot/
├── bot.py                          # Основной файл бота
├── database.py                     # SQLAlchemy модели
├── constants.py                    # Конфигурация (не в git)
├── messages.py                     # Тексты вопросов анкеты
├── openai_helpers.py               # Интеграция с OpenAI API
├── strategy_analyzer.py            # ИИ-анализ стратегии
├── pdf_generator.py                # Генерация PDF/HTML отчетов
├── mindmap_generator.py            # Старая система mindmap
├── markdown_mindmap_generator.py   # Новая система mindmap
├── templates/
│   └── default.html                # HTML шаблон отчета
├── migrations/                     # Alembic миграции
├── out/                           # Выходные файлы
├── Dockerfile                     # Docker конфигурация
├── docker-compose.yml             # Docker Compose конфигурация
├── requirements.txt               # Python зависимости
└── README.md                      # Документация
```

## Команды разработки

```bash
# Создание миграции
alembic revision --autogenerate -m "description"

# Применение миграций
alembic upgrade head

# Запуск бота
python bot.py

# Генерация requirements.txt
pip freeze > requirements.txt
```

## API интеграции

### Telegram Bot API
- Обработка текстовых и голосовых сообщений
- Отправка изображений и документов
- ConversationHandler для многошагового диалога

### OpenAI API
- **GPT-4o-mini**: анализ ответов, категоризация целей, SWOT анализ
- **Whisper-1**: транскрипция голосовых сообщений
- Поддержка прокси для работы в ограниченных сетях

## Система анализа

1. **Сравнение мечты и ценности** - проверка внутренней мотивации
2. **Категоризация целей** - распределение по областям жизни
3. **Анализ текущего состояния** - оценка по 10-балльной шкале
4. **SWOT анализ** - сильные/слабые стороны, возможности/угрозы
5. **Рекомендации** - персональные советы по развитию

## Система отчетов

- **HTML отчет** с профессиональным дизайном
- **Mindmap визуализация** в PNG формате
- **Fallback к PDF** через wkhtmltopdf/WeasyPrint
- **Адаптивная верстка** для всех устройств

## Лицензия

MIT License

## Поддержка

Для вопросов и багрепортов используйте Issues в репозитории.

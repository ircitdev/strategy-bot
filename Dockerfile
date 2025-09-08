FROM python:3.11-slim

# Установка системных зависимостей для WeasyPrint и wkhtmltopdf
RUN apt-get update && apt-get install -y \
    wkhtmltopdf \
    libgobject-2.0-0 \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

# Создаем рабочую директорию
WORKDIR /app

# Копируем requirements.txt и устанавливаем зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь проект
COPY . .

# Создаем директории для вывода
RUN mkdir -p out templates

# Устанавливаем права на выполнение
RUN chmod +x bot.py

# Переменные окружения
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Порт для потенциального webhook (если потребуется)
EXPOSE 8080

# Команда запуска
CMD ["python", "bot.py"]
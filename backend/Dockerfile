FROM python:3.12

WORKDIR /app

# копируем файлы для установки зависимостей
COPY pyproject.toml pdm.lock README.md ./

# устанавливаем pdm и зависимости
RUN pip install --no-cache-dir pdm && \
    pdm install --prod --no-lock --no-editable

# копирую исходный код
COPY src/ ./src/

# точка входа
ENTRYPOINT ["python", "-m", "user_backend"]

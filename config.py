import os
from typing import List


class Settings:
    """Настройки приложения"""

    # Название приложения
    APP_NAME = "Ozon 1C Integration"
    APP_VERSION = "2.0.0"

    # Настройки сервера
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8001"))
    DEBUG = os.getenv("DEBUG", "true").lower() == "true"
    RELOAD = os.getenv("RELOAD", "true").lower() == "true"

    # CORS
    CORS_ORIGINS = ["*"]

    # Логирование
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Ozon API
    OZON_API_URL = "https://api-seller.ozon.ru"
    REQUEST_TIMEOUT = 30
    MAX_RETRIES = 3


# Создаем экземпляр настроек
settings = Settings()
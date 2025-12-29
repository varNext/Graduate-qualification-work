# run.py
import uvicorn
from config import settings

if __name__ == "__main__":
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"Server: http://{settings.HOST}:{settings.PORT}")
    print(f"Docs: http://localhost:{settings.PORT}/docs")
    print("Press Ctrl+C to stop\n")

    # Проверяем тип settings
    if isinstance(settings, dict):
        # Если settings - словарь
        uvicorn.run(
            "main:app",
            host=settings["HOST"],
            port=settings["PORT"],
            reload=settings["RELOAD"],
            log_level=settings["LOG_LEVEL"].lower()
        )
    else:
        # Если settings - объект
        uvicorn.run(
            "main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.RELOAD,
            log_level=settings.LOG_LEVEL.lower()
        )
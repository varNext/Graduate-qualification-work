from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, List, Any, Optional
from datetime import datetime, timezone
import aiohttp
import logging
import asyncio

logger = logging.getLogger(__name__)


class BaseOzonService(ABC):
    """Абстрактный базовый класс для всех Ozon сервисов"""

    def __init__(self, client_id: str, api_key: str, request_id: Optional[str] = None):
        self.client_id = client_id
        self.api_key = api_key
        self.request_id = request_id or ""
        self.session: Optional[aiohttp.ClientSession] = None
        self.base_url = "https://api-seller.ozon.ru"

        # Статистика выполнения
        self.stats = {
            "total_batches": 0,
            "total_postings": 0,
            "errors": 0,
            "warnings": 0,
            "start_time": None,
            "end_time": None,
            "status_filter": None
        }

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def start(self):
        """Инициализация сессии"""
        if not self.session or self.session.closed:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                connector=aiohttp.TCPConnector(limit=20)
            )
            logger.debug(f"[{self.request_id}] Session created")

    async def close(self):
        """Закрытие сессии"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None
            logger.debug(f"[{self.request_id}] Session closed")

    def _get_headers(self) -> Dict[str, str]:
        """Базовые заголовки для всех запросов"""
        return {
            "Client-Id": self.client_id,
            "Api-Key": self.api_key,
            "Content-Type": "application/json"
        }

    def _format_date_for_ozon(self, date_obj: datetime) -> str:
        """Форматирует дату для Ozon API"""
        return date_obj.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    async def _make_api_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Общий метод для HTTP запросов с ретраями"""
        await asyncio.sleep(0.3)  # Rate limiting

        if not self.session or self.session.closed:
            await self.start()

        headers = self._get_headers()
        url = f"{self.base_url}{endpoint}"

        try:
            async with self.session.post(url, json=payload, headers=headers) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    logger.error(f"[{self.request_id}] API error {resp.status}: {error_text[:200]}")
                    raise Exception(f"API error {resp.status}: {error_text[:200]}")

                return await resp.json()

        except aiohttp.ClientError as e:
            logger.error(f"[{self.request_id}] Network error: {e}")
            raise
        except asyncio.TimeoutError:
            logger.error(f"[{self.request_id}] Request timeout")
            raise

    @abstractmethod
    async def stream_postings(
            self,
            period_from: datetime,
            period_to: datetime,
            status_filter: Optional[List[str]] = None,
            **kwargs
    ) -> AsyncGenerator[list, None]:
        """Основной метод для потокового получения данных"""
        pass

    @abstractmethod
    def get_api_version(self) -> str:
        """Получить версию API (v2 для FBO, v3 для FBS)"""
        pass

    def get_execution_stats(self) -> Dict[str, Any]:
        """Получение статистики выполнения"""
        stats = self.stats.copy()

        if stats["start_time"] and stats["end_time"]:
            duration = (stats["end_time"] - stats["start_time"]).total_seconds()
            if duration > 0:
                stats["postings_per_second"] = stats["total_postings"] / duration
            else:
                stats["postings_per_second"] = 0

        return stats
import asyncio
import logging
from typing import AsyncGenerator, Dict, Any, Optional, List
from datetime import datetime

from src.core.base_service import BaseOzonService
from src.fbo.fbo_transformer import FBOTransformer

logger = logging.getLogger(__name__)


class FBOService(BaseOzonService):
    """FBO сервис - работает с API v2"""

    def __init__(self, client_id: str, api_key: str, request_id: Optional[str] = None):
        super().__init__(client_id, api_key, request_id)
        self.transformer = FBOTransformer()

    def get_api_version(self) -> str:
        return "v2"

    async def _get_basic_postings_batch(
            self,
            period_from: datetime,
            period_to: datetime,
            offset: int,
            status_filter: Optional[List[str]] = None,
            limit: int = 1000
    ) -> list:
        """
        Получение базовых данных из Ozon FBO API v2 с фильтрацией по статусу
        """
        endpoint = "/v2/posting/fbo/list"

        # Базовые параметры
        params = {
            "dir": "ASC",
            "filter": {
                "since": self._format_date_for_ozon(period_from),
                "to": self._format_date_for_ozon(period_to)
            },
            "limit": limit,
            "offset": offset,
            "with": {
                "analytics_data": True,
                "financial_data": True,
                "barcodes": True
            }
        }

        # Добавляем фильтр статуса если есть
        if status_filter and len(status_filter) > 0:
            # Ozon API ожидает список статусов
            params["filter"]["status"] = status_filter

        logger.info(
            f"[{self.request_id}] FBO: Getting batch offset={offset}, "
            f"limit={limit}, status={status_filter[0] if status_filter else 'all'}"
        )

        response = await self._make_api_request(endpoint, params)
        result = response.get("result", [])

        return result if isinstance(result, list) else []

    async def stream_postings(
            self,
            period_from: datetime,
            period_to: datetime,
            status_filter: Optional[List[str]] = None,
            batch_size: int = 1000,
            **kwargs
    ) -> AsyncGenerator[list, None]:
        """
        Потоковое получение FBO данных для 1С с фильтрацией по статусу
        """
        self.stats["start_time"] = datetime.now()
        self.stats["status_filter"] = status_filter[0] if status_filter else None

        logger.info(
            f"[{self.request_id}] FBO: Starting processing {period_from} - {period_to}, "
            f"status={status_filter[0] if status_filter else 'all'}"
        )

        offset = 0

        try:
            while True:
                # Получаем батч данных с фильтром статуса
                postings_batch = await self._get_basic_postings_batch(
                    period_from, period_to, offset, status_filter, batch_size
                )

                if not postings_batch:
                    logger.info(f"[{self.request_id}] FBO: No more data")
                    break

                # Трансформируем в формат 1С
                transformed_batch = []
                for posting in postings_batch:
                    try:
                        transformed = await self.transformer.transform_single_posting(posting)
                        if transformed:
                            transformed_batch.append(transformed)
                    except Exception as e:
                        self.stats["errors"] += 1
                        logger.warning(f"[{self.request_id}] FBO transform error: {e}")
                        transformed_batch.append({
                            "raw_data": posting,
                            "transformation_error": str(e)
                        })

                # Возвращаем батч
                if transformed_batch:
                    self.stats["total_batches"] += 1
                    self.stats["total_postings"] += len(transformed_batch)

                    yield transformed_batch

                # Проверяем последнюю страницу
                if len(postings_batch) < batch_size:
                    break

                # Следующая страница
                offset += batch_size
                await asyncio.sleep(0.3)

        except Exception as e:
            logger.error(f"[{self.request_id}] FBO stream error: {e}", exc_info=True)
            raise

        finally:
            self.stats["end_time"] = datetime.now()
            duration = (self.stats["end_time"] - self.stats["start_time"]).total_seconds()
            logger.info(
                f"[{self.request_id}] FBO: Completed. "
                f"Postings: {self.stats['total_postings']}, "
                f"Time: {duration:.2f}s, "
                f"Status: {status_filter[0] if status_filter else 'all'}"
            )
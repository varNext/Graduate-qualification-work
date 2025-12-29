import asyncio
import logging
from typing import AsyncGenerator, Dict, Any, List, Optional
from datetime import datetime

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.base_service import BaseOzonService
from src.fbs.fbs_transformer import FBSTransformer
from src.fbs.approval_service import FBSApprovalService

logger = logging.getLogger(__name__)


class FBSService(BaseOzonService):
    """FBS сервис - работает с API v3"""

    def __init__(self, client_id: str, api_key: str, request_id: Optional[str] = None):
        super().__init__(client_id, api_key, request_id)
        self.transformer = FBSTransformer()
        self.next_token = None

        # Дополнительная статистика для FBS
        self.stats.update({
            "awaiting_packaging": 0,
            "awaiting_deliver": 0,
            "details_processed": 0
        })

    def get_api_version(self) -> str:
        return "v3"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def _make_api_request(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Переопределяем с ретраями для FBS"""
        return await super()._make_api_request(endpoint, payload)

    async def _get_fbs_list_batch(
            self,
            period_from: datetime,
            period_to: datetime,
            offset: int = 0,
            limit: int = 1000,
            status_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Получение списка FBS отправлений (v3 API)
        """
        endpoint = "/v3/posting/fbs/list"

        filter_dict = {
            "since": self._format_date_for_ozon(period_from),
            "to": self._format_date_for_ozon(period_to)
        }

        if status_filter:
            filter_dict["status"] = status_filter

        payload = {
            "dir": "ASC",
            "filter": filter_dict,
            "limit": limit,
            "offset": offset,
            "with": {
                "analytics_data": True,
                "financial_data": True,
                "barcodes": True
            }
        }

        logger.info(f"[{self.request_id}] FBS: Getting list, offset={offset}, limit={limit}")

        response = await self._make_api_request(endpoint, payload)
        return response

    async def _get_fbs_details(self, posting_numbers: List[str]) -> List[Dict[str, Any]]:
        """
        Получение детальной информации по FBS отправлениям
        """
        if not posting_numbers:
            return []

        # Разбиваем на батчи по 50 для API лимитов
        batches = [posting_numbers[i:i + 50] for i in range(0, len(posting_numbers), 50)]
        all_details = []

        for batch in batches:
            endpoint = "/v3/posting/fbs/get"
            payload = {
                "posting_number": batch,
                "with": {
                    "analytics_data": True,
                    "financial_data": True,
                    "barcodes": True,
                    "translit": True,
                    "related_postings": False
                }
            }

            try:
                response = await self._make_api_request(endpoint, payload)
                result = response.get("result", [])

                if isinstance(result, list):
                    all_details.extend(result)
                    logger.debug(f"[{self.request_id}] Got details for {len(result)} postings")
                    self.stats["details_processed"] += len(result)

            except Exception as e:
                logger.error(f"[{self.request_id}] Error getting details: {e}")
                continue

        return all_details

    async def stream_postings(
            self,
            period_from: datetime,
            period_to: datetime,
            status_filter: Optional[str] = None,
            require_details: bool = True,
            **kwargs
    ) -> AsyncGenerator[list, None]:
        """
        Основной метод: потоковое получение FBS данных для 1С без автоподтвреждения об отгрузке
        """
        self.stats["start_time"] = datetime.now()

        logger.info(f"[{self.request_id}] FBS: Starting processing {period_from} - {period_to}")

        offset = 0
        has_more = True

        try:
            while has_more:
                # Получаем список отправлений
                list_response = await self._get_fbs_list_batch(
                    period_from=period_from,
                    period_to=period_to,
                    offset=offset,
                    status_filter=status_filter
                )

                result = list_response.get("result", {})
                postings = result.get("postings", [])

                if not postings:
                    logger.info(f"[{self.request_id}] No more FBS postings")
                    break

                # Получаем детальную информацию
                posting_numbers = [p.get("posting_number") for p in postings if p.get("posting_number")]
                detailed_postings = []

                if posting_numbers and require_details:
                    detailed_postings = await self._get_fbs_details(posting_numbers)
                else:
                    detailed_postings = postings


                # Трансформация в формат 1С
                transformed_batch = []
                for posting in detailed_postings:
                    try:
                        transformed = await self.transformer.transform_single_posting(posting)
                        if transformed:
                            transformed_batch.append(transformed)

                            # Обновляем статистику
                            status = posting.get("status", "")
                            if status == "awaiting_packaging":
                                self.stats["awaiting_packaging"] += 1
                            elif status == "awaiting_deliver":
                                self.stats["awaiting_deliver"] += 1

                    except Exception as e:
                        self.stats["errors"] += 1
                        logger.debug(f"[{self.request_id}] FBS transform error: {e}")
                        transformed_batch.append({
                            "raw_data": posting,
                            "transformation_error": str(e)
                        })

                # Возвращаем батч
                if transformed_batch:
                    self.stats["total_batches"] += 1
                    self.stats["total_postings"] += len(transformed_batch)

                    yield transformed_batch

                # Проверяем есть ли следующая страница
                has_more = result.get("has_next", False)
                # Если есть следующая страница, увеличиваем offset на количество полученных элементов
                if has_more:
                    offset += len(postings)
                    logger.debug(f"[{self.request_id}] Moving to next page, new offset={offset}")
                else:
                    offset = None

                # Rate limiting
                await asyncio.sleep(0.5)

        except Exception as e:
            logger.error(f"[{self.request_id}] FBS stream error: {e}", exc_info=True)
            raise

        finally:
            self.stats["end_time"] = datetime.now()
            duration = (self.stats["end_time"] - self.stats["start_time"]).total_seconds()

            logger.info(
                f"[{self.request_id}] FBS: Completed. "
                f"Batches: {self.stats['total_batches']}, "
                f"Postings: {self.stats['total_postings']}, "
                f"Time: {duration:.2f}s"
            )


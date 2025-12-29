# test_integration.py
import pytest
from unittest.mock import AsyncMock, patch
import asyncio
from datetime import datetime


# Мокаем реальные запросы к Ozon API
@pytest.mark.asyncio
async def test_fbs_service_integration():
    """Тест интеграции FBSService с моком Ozon API"""
    with patch('aiohttp.ClientSession.post') as mock_post:
        # Настраиваем мок ответа
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {
            "result": {
                "postings": [
                    {
                        "posting_number": "FBS-123456",
                        "status": "awaiting_packaging",
                        "products": [{"sku": "SKU001", "quantity": 2}]
                    }
                ],
                "has_next": False
            }
        }
        mock_post.return_value.__aenter__.return_value = mock_response

        # Тестируем ваш сервис
        from src.fbs.fbs_service import FBSService

        service = FBSService(
            client_id="test_client",
            api_key="test_key",
            request_id="test_001"
        )

        # Тестируем получение списка отправлений
        result = await service._get_fbs_list_batch(
            period_from=datetime(2024, 1, 1),
            period_to=datetime(2024, 1, 10)
        )

        assert "result" in result
        assert len(result["result"]["postings"]) == 1
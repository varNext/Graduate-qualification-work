# test_with_mock.py
import pytest
import asyncio
from datetime import datetime

# Изменяем URL на мок-сервер
from src.fbs.fbs_service import FBSService


@pytest.mark.asyncio
async def test_with_mock_server():
    """Тест с мок-сервером"""

    # Создаем сервис с URL мок-сервера
    service = FBSService(
        client_id="test_client_id",
        api_key="test_api_key_1234567890",
        request_id="test_mock"
    )

    # Меняем базовый URL (если в вашем коде есть возможность)
    # Или патчим метод _make_api_request

    from unittest.mock import patch
    import httpx

    async def mock_request(endpoint, payload):
        """Мок запроса к мок-серверу"""
        async with httpx.AsyncClient(base_url="http://localhost:8000") as client:
            response = await client.post(
                endpoint,
                json=payload,
                headers={
                    "Client-Id": "test_client_id",
                    "Api-Key": "test_api_key_1234567890"
                }
            )
            return response.json()

    with patch.object(service, '_make_api_request', mock_request):
        # Тестируем получение данных
        result = await service._get_fbs_list_batch(
            period_from=datetime(2024, 1, 1),
            period_to=datetime(2024, 1, 31)
        )

        assert "result" in result
        print(f"✅ Получено {len(result['result']['postings'])} отправлений с мок-сервера")
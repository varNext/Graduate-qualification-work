# src/test/test_fbs_integration.py
import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from datetime import datetime


@pytest.mark.asyncio
async def test_fbs_service_integration():
    """Тест интеграции FBSService с моком Ozon API"""

    # Создаем мок ответа прямо в тесте
    mock_ozon_response = {
        "result": {
            "postings": [
                {
                    "posting_number": "FBS-001",
                    "status": "awaiting_packaging",
                    "created_at": "2024-01-10T10:00:00Z",
                    "products": [{"sku": "SKU001", "quantity": 1}]
                }
            ],
            "has_next": False
        }
    }

    # Мокаем HTTP запрос
    mock_response = AsyncMock()
    mock_response.status = 200
    mock_response.json.return_value = mock_ozon_response

    with patch('aiohttp.ClientSession.post') as mock_post:
        mock_post.return_value.__aenter__.return_value = mock_response

        from src.fbs.fbs_service import FBSService

        service = FBSService(
            client_id="test_client",
            api_key="test_key",
            request_id="test_001"
        )

        # Тестируем получение списка отправлений
        result = await service._get_fbs_list_batch(
            period_from=datetime(2024, 1, 1),
            period_to=datetime(2024, 1, 10),
            offset=0,
            limit=100
        )

        assert "result" in result
        assert "postings" in result["result"]
        assert len(result["result"]["postings"]) == 1
        assert result["result"]["postings"][0]["posting_number"] == "FBS-001"

        print("✅ test_fbs_service_integration пройден")


@pytest.mark.asyncio
async def test_fbs_service_pagination():
    """Тест пагинации в FBSService"""

    # Создаем моки для двух страниц
    first_page = {
        "result": {
            "postings": [{"posting_number": f"FBS-{i:03d}"} for i in range(5)],
            "has_next": True
        }
    }

    second_page = {
        "result": {
            "postings": [{"posting_number": f"FBS-{i + 5:03d}"} for i in range(3)],
            "has_next": False
        }
    }

    mock_responses = [first_page, second_page]

    with patch('src.fbs.fbs_service.FBSService._make_api_request') as mock_request:
        mock_request.side_effect = lambda *args, **kwargs: mock_responses.pop(0)

        from src.fbs.fbs_service import FBSService

        service = FBSService("test", "test", "test")

        # Мокаем детали, чтобы упростить тест
        with patch.object(service, '_get_fbs_details', AsyncMock(return_value=[])):
            batches = []
            async for batch in service.stream_postings(
                    period_from=datetime(2024, 1, 1),
                    period_to=datetime(2024, 1, 10),
                    require_details=False  # Упрощаем тест
            ):
                batches.append(batch)

            # Проверяем, что было два вызова API (две страницы)
            assert mock_request.call_count == 2
            print("✅ test_fbs_service_pagination пройден")


@pytest.mark.asyncio
async def test_fbs_service_empty_response():
    """Тест пустого ответа от API"""

    mock_response = {
        "result": {
            "postings": [],  # Пустой массив
            "has_next": False
        }
    }

    with patch('src.fbs.fbs_service.FBSService._make_api_request') as mock_request:
        mock_request.return_value = mock_response

        from src.fbs.fbs_service import FBSService

        service = FBSService("test", "test", "test")

        # Мокаем детали
        with patch.object(service, '_get_fbs_details', AsyncMock(return_value=[])):
            batches = []
            async for batch in service.stream_postings(
                    period_from=datetime(2024, 1, 1),
                    period_to=datetime(2024, 1, 10),
                    require_details=False
            ):
                batches.append(batch)

            # Проверяем, что API вызвано 1 раз
            assert mock_request.call_count == 1
            # Проверяем, что нет батчей (пустой ответ)
            assert len(batches) == 0

            print("✅ test_fbs_service_empty_response пройден")


@pytest.mark.asyncio
async def test_fbs_service_single_page():
    """Тест одной страницы (has_next=False с первого раза)"""

    mock_response = {
        "result": {
            "postings": [
                {"posting_number": "FBS-001"},
                {"posting_number": "FBS-002"},
                {"posting_number": "FBS-003"}
            ],
            "has_next": False  # Только одна страница
        }
    }

    with patch('src.fbs.fbs_service.FBSService._make_api_request') as mock_request:
        mock_request.return_value = mock_response

        from src.fbs.fbs_service import FBSService

        service = FBSService("test", "test", "test")

        # Мокаем детали
        with patch.object(service, '_get_fbs_details', AsyncMock(return_value=[])):
            batches = []
            async for batch in service.stream_postings(
                    period_from=datetime(2024, 1, 1),
                    period_to=datetime(2024, 1, 10),
                    require_details=False
            ):
                batches.append(batch)

            # Проверяем, что API вызвано только 1 раз
            assert mock_request.call_count == 1
            # Не должно быть второго вызова, так как has_next=False

            print("✅ test_fbs_service_single_page пройден")


@pytest.mark.asyncio
async def test_fbs_service_offset_calculation():
    """Тест правильного расчета offset"""

    first_page = {
        "result": {
            "postings": [{"posting_number": f"FBS-{i:03d}"} for i in range(3)],
            "has_next": True
        }
    }

    second_page = {
        "result": {
            "postings": [{"posting_number": f"FBS-{i + 3:03d}"} for i in range(2)],
            "has_next": False
        }
    }

    mock_responses = [first_page, second_page]
    captured_offsets = []

    def capture_offset(endpoint, payload):
        """Функция для захвата offset из payload"""
        captured_offsets.append(payload.get("offset", 0))
        return mock_responses.pop(0)

    with patch('src.fbs.fbs_service.FBSService._make_api_request') as mock_request:
        mock_request.side_effect = capture_offset

        from src.fbs.fbs_service import FBSService

        service = FBSService("test", "test", "test")

        # Мокаем детали
        with patch.object(service, '_get_fbs_details', AsyncMock(return_value=[])):
            batches = []
            async for batch in service.stream_postings(
                    period_from=datetime(2024, 1, 1),
                    period_to=datetime(2024, 1, 10),
                    require_details=False
            ):
                batches.append(batch)

            # Проверяем offsets
            assert captured_offsets == [0, 3]  # Первый запрос offset=0, второй offset=3

            print("✅ test_fbs_service_offset_calculation пройден")


# ============ ТЕСТЫ ДЛЯ ПРОВЕРКИ СТАТИСТИКИ ============
@pytest.mark.asyncio
async def test_fbs_service_statistics():
    """Тест сбора статистики в FBSService"""

    mock_response = {
        "result": {
            "postings": [
                {"posting_number": "FBS-001", "status": "awaiting_packaging"},
                {"posting_number": "FBS-002", "status": "awaiting_deliver"},
                {"posting_number": "FBS-003", "status": "awaiting_packaging"}
            ],
            "has_next": False
        }
    }

    with patch('src.fbs.fbs_service.FBSService._make_api_request') as mock_request:
        mock_request.return_value = mock_response

        from src.fbs.fbs_service import FBSService

        service = FBSService("test", "test", "test")

        # Мокаем детали и трансформер
        with patch.object(service, '_get_fbs_details', AsyncMock(return_value=mock_response["result"]["postings"])):
            with patch.object(service.transformer, 'transform_single_posting',
                              AsyncMock(return_value={"posting_number": "mock"})):
                batches = []
                async for batch in service.stream_postings(
                        period_from=datetime(2024, 1, 1),
                        period_to=datetime(2024, 1, 10),
                        require_details=True,
                        auto_confirm=False
                ):
                    batches.append(batch)

                # Проверяем статистику
                assert service.stats["total_batches"] == 1
                # Трансформер возвращает мок, так что будет 3 отправления
                assert service.stats["total_postings"] == 3

                print("✅ test_fbs_service_statistics пройден")


# ============ ЗАПУСК ВСЕХ ТЕСТОВ ============
if __name__ == "__main__":
    # Проверяем, что тесты можно запустить напрямую
    print("📋 Запуск тестов FBS интеграции...")

    # Запуск через pytest
    import sys

    sys.exit(pytest.main([__file__, "-v"]))
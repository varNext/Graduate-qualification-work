# src/test/test_approval_service.py
import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from datetime import datetime


@pytest.mark.asyncio
async def test_approval_service_can_approve(approval_service_fixture):
    """Тест проверки возможности подтверждения"""

    # Подходящее для подтверждения отправление
    valid_posting = {
        "posting_number": "FBS-123",
        "status": "awaiting_packaging",
        "products": [
            {"sku": "SKU001", "quantity": 2}
        ]
    }

    can_approve = await approval_service_fixture.can_approve_posting(valid_posting)
    assert can_approve is True

    # Неподходящее отправление (неправильный статус)
    invalid_status_posting = {
        "posting_number": "FBS-124",
        "status": "delivered",  # Уже доставлено
        "products": [{"sku": "SKU001", "quantity": 1}]
    }

    can_approve = await approval_service_fixture.can_approve_posting(invalid_status_posting)
    assert can_approve is False

    # Неподходящее отправление (нет товаров)
    no_products_posting = {
        "posting_number": "FBS-125",
        "status": "awaiting_packaging",
        "products": []
    }

    can_approve = await approval_service_fixture.can_approve_posting(no_products_posting)
    assert can_approve is False

    print("✅ test_approval_service_can_approve пройден")


@pytest.mark.asyncio
async def test_approval_service_approve_success(approval_service_fixture):
    """Тест успешного подтверждения отправления"""

    posting_data = {
        "posting_number": "FBS-123456",
        "packages": [
            {
                "weight": 1000,
                "width": 10,
                "height": 10,
                "depth": 10,
                "products": [
                    {"sku": "SKU001", "quantity": 1, "item_index": 1}
                ]
            }
        ]
    }

    # Мокаем HTTP запрос
    with patch('aiohttp.ClientSession.post') as mock_post:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {"result": "approved"}
        mock_post.return_value.__aenter__.return_value = mock_response

        await approval_service_fixture.start()
        result = await approval_service_fixture.approve_posting(posting_data)

        assert result["success"] is True
        assert result["posting_number"] == "FBS-123456"
        assert "approved_at" in result

        print("✅ test_approval_service_approve_success пройден")


@pytest.mark.asyncio
async def test_approval_service_approve_failure(approval_service_fixture):
    """Тест неудачного подтверждения отправления"""

    posting_data = {
        "posting_number": "FBS-123456",
        "packages": []  # Пустые packages
    }

    # Мокаем неудачный HTTP запрос
    with patch('aiohttp.ClientSession.post') as mock_post:
        mock_response = AsyncMock()
        mock_response.status = 400
        mock_response.text.return_value = "Bad Request"
        mock_post.return_value.__aenter__.return_value = mock_response

        await approval_service_fixture.start()
        result = await approval_service_fixture.approve_posting(posting_data)

        assert result["success"] is False
        assert result["status_code"] == 400

        print("✅ test_approval_service_approve_failure пройден")


@pytest.mark.asyncio
async def test_approval_service_default_package(approval_service_fixture):
    """Тест создания упаковки по умолчанию"""

    posting_data = {
        "posting_number": "FBS-123",
        "products": [
            {"sku": "SKU001", "quantity": 2, "dimensions": {"weight": 500}},
            {"sku": "SKU002", "quantity": 1, "dimensions": {"weight": 300}}
        ]
    }

    packages = approval_service_fixture._create_default_package(posting_data)

    assert len(packages) == 1
    assert packages[0]["weight"] > 0
    assert len(packages[0]["products"]) == 2

    print("✅ test_approval_service_default_package пройден")
# src/test/conftest.py
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from typing import Dict, Any

from fastapi.testclient import TestClient
from httpx import AsyncClient

from main import app  # Импортируем ваше FastAPI приложение


@pytest.fixture(scope="session")
def event_loop():
    """Создаем event loop для асинхронных тестов"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="module")
def test_client():
    """Синхронный тестовый клиент"""
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="module")
async def async_client():
    """Асинхронный тестовый клиент"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_ozon_api_response():
    """Мок ответа Ozon API для списка отправлений"""
    return {
        "result": {
            "postings": [
                {
                    "posting_number": "FBS-001",
                    "order_id": 123456,
                    "status": "awaiting_packaging",
                    "created_at": "2024-01-10T10:00:00Z",
                    "in_process_at": "2024-01-10T10:05:00Z",
                    "shipment_date": "2024-01-11T00:00:00Z",
                    "products": [
                        {
                            "sku": 789012,
                            "name": "Тестовый товар FBS",
                            "quantity": 2,
                            "price": "1500.00",
                            "currency_value": {"currency_code": "RUB"},
                            "offer_id": "OFFER-001",
                            "is_kgt": False,
                            "dimensions": {"weight": 500, "height": 10, "width": 10, "depth": 10}
                        }
                    ],
                    "analytics_data": {
                        "warehouse_name": "Московский склад",
                        "warehouse_id": 123,
                        "region": "Московская область",
                        "city": "Москва",
                        "delivery_type": "standard",
                        "tpl_provider": "CDEK",
                        "delivery_date_begin": "2024-01-12T00:00:00Z",
                        "delivery_date_end": "2024-01-14T00:00:00Z",
                        "is_legal": False,
                        "is_premium": False
                    },
                    "financial_data": {
                        "products": [
                            {
                                "price": 1500,
                                "quantity": 2,
                                "commissions": [{"value": 150, "type": "marketplace"}],
                                "payout": {"total": 2850}
                            }
                        ],
                        "posting_services": {
                            "delivery_cost": 300,
                            "refund_cost": 0
                        }
                    },
                    "delivery_method": {
                        "id": 1,
                        "name": "Курьерская доставка",
                        "tpl_provider": "CDEK"
                    },
                    "address": {
                        "address_tail": "ул. Тестовая, д. 1, кв. 1",
                        "city": "Москва",
                        "country": "Россия",
                        "region": "Московская область",
                        "zip_code": "123456"
                    },
                    "customer": {
                        "name": "Иван Иванов",
                        "phone": "+79991234567",
                        "email": "test@example.com"
                    },
                    "packages": [
                        {
                            "package_id": "PKG-001",
                            "weight": 1000,
                            "width": 20,
                            "height": 15,
                            "depth": 10,
                            "products": [
                                {
                                    "sku": 789012,
                                    "quantity": 2,
                                    "item_index": 1
                                }
                            ]
                        }
                    ],
                    "tracking_number": "TRACK123456789",
                    "tpl_integration_type": "integrated",
                    "is_express": False,
                    "is_multibox": False,
                    "parent_posting_number": None,
                    "is_partial": False
                }
            ],
            "has_next": False
        }
    }


@pytest.fixture
def mock_ozon_approval_response():
    """Мок ответа Ozon API на подтверждение отгрузки"""
    return {
        "result": "approved",
        "posting_number": "FBS-001"
    }


@pytest.fixture
def mock_ozon_details_response():
    """Мок ответа Ozon API для деталей отправления"""
    return {
        "result": [
            {
                "posting_number": "FBS-001",
                "status": "awaiting_packaging",
                "products": [{"sku": 123, "quantity": 1}],
                "analytics_data": {
                    "warehouse_name": "Тестовый склад",
                    "city": "Москва"
                }
            }
        ]
    }


@pytest.fixture
def fbs_service_fixture():
    """Фикстура для FBSService"""
    from src.fbs.fbs_service import FBSService
    return FBSService(
        client_id="test_client_id",
        api_key="test_api_key",
        request_id="test_request_001"
    )


@pytest.fixture
def approval_service_fixture():
    """Фикстура для FBSApprovalService"""
    from src.fbs.approval_service import FBSApprovalService
    return FBSApprovalService(
        client_id="test_client_id",
        api_key="test_api_key"
    )
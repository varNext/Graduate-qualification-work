# src/test/conftest.py
import pytest
from unittest.mock import AsyncMock
from datetime import datetime

@pytest.fixture
def mock_ozon_api_response():
    """Мок ответа Ozon API"""
    return {
        "result": {
            "postings": [
                {
                    "posting_number": "FBS-001",
                    "status": "awaiting_packaging",
                    "created_at": "2024-01-10T10:00:00Z",
                    "products": [{"sku": 789012, "name": "Товар", "quantity": 2}]
                }
            ],
            "has_next": False
        }
    }

@pytest.fixture
def fbs_service_fixture():
    """Фикстура для FBSService"""
    from src.fbs.fbs_service import FBSService
    return FBSService(
        client_id="test_client",
        api_key="test_key",
        request_id="test_001"
    )

@pytest.fixture
def approval_service_fixture():
    """Фикстура для FBSApprovalService"""
    from src.fbs.approval_service import FBSApprovalService
    return FBSApprovalService("test_client", "test_key")
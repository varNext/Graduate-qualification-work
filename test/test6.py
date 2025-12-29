# src/test/test6.py - Асинхронная версия
import pytest
import asyncio
from src.fbs.fbs_transformer import FBSTransformer


@pytest.mark.asyncio
async def test_fbs_transformer_basic():
    """Тест базового преобразования FBS данных"""
    transformer = FBSTransformer()

    sample_posting = {
        "posting_number": "FBS-123456",
        "order_id": 987654,
        "status": "awaiting_packaging",
        "created_at": "2024-01-10T10:00:00Z",
        "in_process_at": "2024-01-10T10:05:00Z",
        "products": [
            {
                "sku": 123456,
                "offer_id": "OFFER-001",
                "name": "Тестовый товар",
                "quantity": 2,
                "price": "1500.50"
            }
        ],
        "analytics_data": {
            "warehouse_name": "Московский склад",
            "city": "Москва",
            "region": "Московская область"
        }
    }

    # Добавляем await перед вызовом асинхронного метода
    transformed = await transformer.transform_single_posting(sample_posting)

    assert transformed["posting_number"] == "FBS-123456"
    assert transformed["status"] == "awaiting_packaging"
    assert transformed["status_ru"] == "Ожидает упаковки"
    assert len(transformed["товары"]) == 1
    assert transformed["товары"][0]["total"] == 3001.0  # 2 * 1500.50

    print("✅ test_fbs_transformer_basic пройден")


@pytest.mark.asyncio
async def test_fbs_transformer_empty_products():
    """Тест трансформера с пустыми товарами"""
    transformer = FBSTransformer()

    sample_posting = {
        "posting_number": "FBS-123456",
        "products": [],  # Пустой список товаров
        "status": "awaiting_packaging"
    }

    transformed = await transformer.transform_single_posting(sample_posting)

    assert transformed["posting_number"] == "FBS-123456"
    assert transformed["товары"] == []  # Пустой список товаров

    print("✅ test_fbs_transformer_empty_products пройден")


# Эти тесты остаются синхронными, так как методы синхронные
def test_fbs_transformer_status_translation():
    """Тест перевода статусов"""
    transformer = FBSTransformer()

    status_test_cases = [
        ("awaiting_packaging", "Ожидает упаковки"),
        ("awaiting_deliver", "Ожидает отгрузки"),
        ("delivering", "Доставляется"),
        ("delivered", "Доставлено"),
        ("cancelled", "Отменено"),
        ("unknown_status", "unknown_status")
    ]

    for status_en, expected_ru in status_test_cases:
        translated = transformer._translate_fbs_status(status_en)
        assert translated == expected_ru

    print("✅ test_fbs_transformer_status_translation пройден")


def test_fbs_transformer_utilities():
    """Тест вспомогательных методов трансформера"""
    transformer = FBSTransformer()

    # Тест _safe_float
    assert transformer._safe_float("1500.50") == 1500.50
    assert transformer._safe_float("1 500,50") == 1500.50
    assert transformer._safe_float("invalid") == 0.0
    assert transformer._safe_float(None) == 0.0

    print("✅ test_fbs_transformer_utilities пройден")
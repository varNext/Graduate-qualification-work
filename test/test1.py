import pytest
from fastapi.testclient import TestClient
from main import app

# Создаем клиент для тестирования
client = TestClient(app)


def test_root_endpoint():
    """Проверка корневого эндпоинта"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data
    print("✅ test_root_endpoint пройден")


def test_health_check():
    """Проверка health check"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    print("✅ test_health_check пройден")


def test_fbo_without_auth():
    """Проверка FBO без авторизации"""
    response = client.post(
        "/fbo/postings",
        json={
            "period_from": "2024-01-01T00:00:00Z",
            "period_to": "2024-01-15T23:59:59Z"
        }
    )
    assert response.status_code == 401
    print("✅ test_fbo_without_auth пройден")


def test_fbo_with_auth():
    """Проверка FBO с авторизацией"""
    response = client.post(
        "/fbo/postings",
        json={
            "period_from": "2024-01-01T00:00:00Z",
            "period_to": "2024-01-15T23:59:59Z"
        },
        headers={
            "Client-Id": "test_client",
            "Api-Key": "test_key"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    print("✅ test_fbo_with_auth пройден")


def test_fbs_endpoints():
    """Проверка всех FBS эндпоинтов"""
    # FBS postings
    response = client.post(
        "/fbs/postings",
        json={
            "period_from": "2024-01-01T00:00:00Z",
            "period_to": "2024-01-15T23:59:59Z",
            "auto_confirm": False
        },
        headers={
            "Client-Id": "test_client",
            "Api-Key": "test_key"
        }
    )
    assert response.status_code == 200

    # FBS approve
    response = client.post(
        "/fbs/approve",
        json={
            "posting_number": "TEST-123",
            "packages_data": []
        },
        headers={
            "Client-Id": "test_client",
            "Api-Key": "test_key"
        }
    )
    assert response.status_code == 200
    print("✅ test_fbs_endpoints пройден")


def run_all_tests():
    """Запуск всех тестов"""
    print("🚀 Запуск тестов FastAPI приложения...")

    tests = [
        test_root_endpoint,
        test_health_check,
        test_fbo_without_auth,
        test_fbo_with_auth,
        test_fbs_endpoints
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"❌ {test_func.__name__} провален: {e}")
            failed += 1

    print(f"\n📊 Итог: {passed} пройдено, {failed} провалено")
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
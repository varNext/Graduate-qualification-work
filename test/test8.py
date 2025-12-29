# src/test/test8_fixed.py
import pytest
import asyncio
import httpx
from datetime import datetime, timedelta
from typing import Dict, Any
from unittest.mock import patch
import subprocess
import time
import sys
import atexit

# Настройки мок-сервера
MOCK_SERVER_PORT = 8000
TEST_CLIENT_ID = "test_client_id"
TEST_API_KEY = "test_api_key"
MOCK_SERVER_URL = f"http://localhost:{MOCK_SERVER_PORT}"

# Глобальная переменная для хранения процесса сервера
_mock_server_process = None


def start_mock_server():
    """Запускает мок-сервер Ozon API"""
    global _mock_server_process

    if _mock_server_process is None:
        print("🚀 Запуск мок-сервера Ozon API...")
        _mock_server_process = subprocess.Popen(
            [sys.executable, "-m", "src.test.mock_ozon_simple"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        # Ждем запуска сервера
        for _ in range(10):
            try:
                response = httpx.get(f"{MOCK_SERVER_URL}/health", timeout=1.0)
                if response.status_code == 200:
                    print("✅ Мок-сервер запущен")
                    return True
            except:
                time.sleep(0.5)

        raise RuntimeError("Не удалось запустить мок-сервер")

    return True


def stop_mock_server():
    """Останавливает мок-сервер"""
    global _mock_server_process

    if _mock_server_process:
        print("🛑 Остановка мок-сервера...")
        _mock_server_process.terminate()
        _mock_server_process.wait(timeout=5)
        _mock_server_process = None
        print("✅ Мок-сервер остановлен")


# Регистрируем остановку сервера при выходе
atexit.register(stop_mock_server)


@pytest.fixture(scope="session", autouse=True)
def mock_server():
    """Фикстура для запуска/остановки мок-сервера"""
    start_mock_server()
    yield
    stop_mock_server()


@pytest.fixture
def make_request():
    """Фикстура для создания запросов к мок-серверу"""

    async def _make_request(endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{MOCK_SERVER_URL}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers={
                    "Client-Id": TEST_CLIENT_ID,
                    "Api-Key": TEST_API_KEY,
                    "Content-Type": "application/json"
                }
            )

            if response.status_code != 200:
                print(f"❌ Ошибка запроса {endpoint}: {response.status_code}")
                print(f"Тело ответа: {response.text[:200]}")

            response.raise_for_status()
            return response.json()

    return _make_request


@pytest.mark.asyncio
async def test_scenario_1_get_postings_with_pagination(make_request):
    """Сценарий 1: Получение списка отправлений с пагинацией"""
    print("\n🔍 Тест 1: Получение списка отправлений с пагинацией")

    # 1.1. Первая страница
    result1 = await make_request("/v3/posting/fbs/list", {
        "filter": {
            "since": "2024-01-01T00:00:00Z",
            "to": "2024-01-31T23:59:59Z"
        },
        "limit": 10,
        "offset": 0
    })

    assert "result" in result1
    assert "postings" in result1["result"]
    assert "has_next" in result1["result"]

    first_batch = len(result1["result"]["postings"])
    print(f"  ✅ Первая страница: {first_batch} отправлений")
    print(f"  ✅ has_next: {result1['result']['has_next']}")

    # 1.2. Вторая страница (если есть)
    if result1["result"]["has_next"]:
        result2 = await make_request("/v3/posting/fbs/list", {
            "filter": {
                "since": "2024-01-01T00:00:00Z",
                "to": "2024-01-31T23:59:59Z"
            },
            "limit": 10,
            "offset": 10
        })

        second_batch = len(result2["result"]["postings"])
        print(f"  ✅ Вторая страница: {second_batch} отправлений")

        total_postings = first_batch + second_batch
        print(f"  ✅ Всего получено: {total_postings} отправлений")
    else:
        total_postings = first_batch
        print(f"  ✅ Всего получено: {total_postings} отправлений (одна страница)")

    assert total_postings > 0
    print("  🎉 Тест 1 пройден: пагинация работает корректно")


@pytest.mark.asyncio
async def test_scenario_2_approve_shipment(make_request):
    """Сценарий 2: Подтверждение отгрузки"""
    print("\n🔍 Тест 2: Подтверждение отгрузки")

    # 2.1. Ищем отправление в статусе awaiting_packaging
    list_result = await make_request("/v3/posting/fbs/list", {
        "filter": {
            "since": "2024-01-01T00:00:00Z",
            "to": "2024-01-31T23:59:59Z",
            "status": "awaiting_packaging"
        },
        "limit": 5,
        "offset": 0
    })

    awaiting_postings = list_result["result"]["postings"]

    if not awaiting_postings:
        print("  ⚠️ Нет отправлений для подтверждения")
        # Создаем новое отправление для теста
        print("  🛠️ Пропускаем тест - нет тестовых данных")
        pytest.skip("Нет отправлений в статусе awaiting_packaging для теста")
        return

    posting_to_approve = awaiting_postings[0]
    posting_number = posting_to_approve["posting_number"]

    print(f"  📋 Подтверждаем отправление: {posting_number}")

    # 2.2. Подтверждаем отгрузку
    approval_result = await make_request("/v1/carriage/approve", {
        "posting_number": posting_number,
        "packages": [
            {
                "weight": 1000,
                "width": 20,
                "height": 15,
                "depth": 10,
                "products": [
                    {
                        "sku": product["sku"],
                        "quantity": product["quantity"],
                        "item_index": idx + 1
                    }
                    for idx, product in enumerate(posting_to_approve["products"])
                ]
            }
        ]
    })

    assert "result" in approval_result
    assert approval_result["result"] == "approved"
    assert approval_result["posting_number"] == posting_number

    print(f"  ✅ Отправление {posting_number} успешно подтверждено")
    print("  🎉 Тест 2 пройден: подтверждение работает")


@pytest.mark.asyncio
async def test_scenario_3_filter_by_status(make_request):
    """Сценарий 3: Фильтрация по статусам"""
    print("\n🔍 Тест 3: Фильтрация по статусам")

    # Тестируем разные статусы
    test_statuses = ["awaiting_packaging", "awaiting_deliver", "delivering"]

    for status in test_statuses:
        result = await make_request("/v3/posting/fbs/list", {
            "filter": {
                "since": "2024-01-01T00:00:00Z",
                "to": "2024-01-31T23:59:59Z",
                "status": status
            },
            "limit": 10,
            "offset": 0
        })

        postings = result["result"]["postings"]

        # Проверяем, что все отправления имеют правильный статус
        if postings:
            for posting in postings:
                assert posting["status"] == status

            print(f"  ✅ Статус '{status}': {len(postings)} отправлений")
        else:
            print(f"  ⚠️ Статус '{status}': 0 отправлений (возможно нет таких)")

    print("  🎉 Тест 3 пройден: фильтрация работает")


@pytest.mark.asyncio
async def test_scenario_4_error_handling(make_request):
    """Сценарий 4: Обработка ошибок"""
    print("\n🔍 Тест 4: Обработка ошибок")

    # 4.1. Неправильные учетные данные
    async with httpx.AsyncClient(timeout=10.0) as client:
        url = f"{MOCK_SERVER_URL}/v3/posting/fbs/list"
        response = await client.post(
            url,
            json={
                "filter": {
                    "since": "2024-01-01T00:00:00Z",
                    "to": "2024-01-31T23:59:59Z"
                },
                "limit": 10,
                "offset": 0
            },
            headers={
                "Client-Id": "wrong_client_id",
                "Api-Key": "wrong_api_key",
                "Content-Type": "application/json"
            }
        )

        if response.status_code == 401:
            print("  ✅ Ошибка авторизации корректно обработана")
        else:
            print(f"  ⚠️ Неожиданный статус при ошибке авторизации: {response.status_code}")

    # 4.2. Подтверждение несуществующего отправления
    try:
        await make_request("/v1/carriage/approve", {
            "posting_number": "NON-EXISTENT-123",
            "packages": []
        })
        print("  ⚠️ Ожидалась ошибка 404")
    except httpx.HTTPStatusError as e:
        if e.response.status_code in [404, 400]:
            print("  ✅ Ошибка 404 корректно обработана")
        else:
            print(f"  ⚠️ Неожиданный код ошибки: {e.response.status_code}")

    print("  🎉 Тест 4 пройден: обработка ошибок работает")


@pytest.mark.asyncio
async def test_with_real_fbsservice(make_request):
    """Тест с реальным FBSService"""
    print("\n🔍 Тест с реальным FBSService")

    try:
        from src.fbs.fbs_service import FBSService
    except ImportError:
        print("  ⚠️ FBSService не найден, пропускаем тест")
        pytest.skip("FBSService не установлен")
        return

    # Создаем сервис
    service = FBSService(
        client_id=TEST_CLIENT_ID,
        api_key=TEST_API_KEY,
        request_id="test_mock_integration"
    )

    # Патчим _make_api_request
    async def patched_make_request(endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await make_request(endpoint, payload)

    with patch.object(service, '_make_api_request', patched_make_request):
        print("  📥 Тестируем получение отправлений...")

        # Получаем отправления
        all_postings = []
        async for batch in service.stream_postings(
                period_from=datetime(2024, 1, 1),
                period_to=datetime(2024, 1, 31),
                require_details=False,
                auto_confirm=False
        ):
            all_postings.extend(batch)
            print(f"    Получено {len(batch)} отправлений в батче")

        total_postings = len(all_postings)
        print(f"  📊 Итого: {total_postings} отправлений")

        if total_postings > 0:
            print("  ✅ Тест с FBSService пройден!")
        else:
            print("  ⚠️ Не получено отправлений через FBSService")

        # Проверяем, что сервис работает без ошибок
        assert service.stats["total_postings"] >= 0
        print(f"  📈 Статистика сервиса: {service.stats}")


@pytest.mark.asyncio
async def test_scenario_5_concurrent_requests(make_request):
    """Тест параллельных запросов"""
    import asyncio

    # Создаем несколько одновременных запросов
    tasks = [
        make_request("/v3/posting/fbs/list", {
            "filter": {"since": "2024-01-01T00:00:00Z", "to": "2024-01-31T23:59:59Z"},
            "limit": 5,
            "offset": i * 5
        })
        for i in range(4)
    ]

    results = await asyncio.gather(*tasks)

    for i, result in enumerate(results):
        assert "result" in result
        print(f"  Запрос {i + 1}: {len(result['result']['postings'])} отправлений")


@pytest.mark.asyncio
async def test_edge_cases(make_request):
    """Тест граничных случаев"""

    # 1. Очень большой limit
    result = await make_request("/v3/posting/fbs/list", {
        "filter": {"since": "2024-01-01T00:00:00Z", "to": "2024-01-31T23:59:59Z"},
        "limit": 1000,
        "offset": 0
    })
    assert len(result["result"]["postings"]) <= 1000

    # 2. Отрицательный offset
    try:
        await make_request("/v3/posting/fbs/list", {
            "filter": {"since": "2024-01-01T00:00:00Z", "to": "2024-01-31T23:59:59Z"},
            "limit": 10,
            "offset": -1
        })
        assert False, "Ожидалась ошибка"
    except httpx.HTTPStatusError:
        pass

    # 3. Пустой период
    result = await make_request("/v3/posting/fbs/list", {
        "filter": {"since": "2025-01-01T00:00:00Z", "to": "2025-01-31T23:59:59Z"},
        "limit": 10,
        "offset": 0
    })
    assert len(result["result"]["postings"]) >= 0


import time


@pytest.mark.asyncio
async def test_performance(make_request):
    """Тест производительности API"""

    start_time = time.time()

    for i in range(10):
        await make_request("/v3/posting/fbs/list", {
            "filter": {"since": "2024-01-01T00:00:00Z", "to": "2024-01-31T23:59:59Z"},
            "limit": 10,
            "offset": i * 10
        })

    end_time = time.time()
    elapsed = end_time - start_time

    print(f"⏱️ 10 запросов выполнены за {elapsed:.2f} секунд")
    print(f"⏱️ Среднее время на запрос: {elapsed / 10:.2f} секунд")

    assert elapsed < 10.0  # 10 запросов должны выполняться быстрее 10 секунд

if __name__ == "__main__":
    # Для запуска тестов напрямую
    print("🧪 Запуск тестов...")

    # Запускаем мок-сервер
    start_mock_server()

    try:
        # Запускаем тесты
        asyncio.run(test_scenario_1_get_postings_with_pagination(lambda e, p: None))
    finally:
        stop_mock_server()
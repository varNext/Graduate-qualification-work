# src/test/mock_ozon_simple.py
"""
Минимальный мок-сервер Ozon API
"""
from fastapi import FastAPI, Header, HTTPException
import uvicorn
from datetime import datetime, timedelta

app = FastAPI(title="Mock Ozon API", version="1.0.0")

# Генерация тестовых данных
MOCK_POSTINGS = []
base_date = datetime(2024, 1, 1, 10, 0, 0)

for i in range(1, 21):
    statuses = ["awaiting_packaging", "awaiting_deliver", "delivering", "delivered", "cancelled"]
    status = statuses[i % len(statuses)]

    MOCK_POSTINGS.append({
        "posting_number": f"FBS-{i:04d}",
        "order_id": 100000 + i,
        "status": status,
        "created_at": (base_date + timedelta(days=i)).isoformat() + "Z",
        "in_process_at": (base_date + timedelta(days=i, hours=1)).isoformat() + "Z",
        "products": [
            {
                "sku": 1000 + i,
                "offer_id": f"OFFER-{i:03d}",
                "name": f"Тестовый товар {i}",
                "quantity": 1 + (i % 3),
                "price": str(1000.0 + (i * 100)),
                "currency_value": {"currency_code": "RUB"}
            }
        ],
        "analytics_data": {
            "warehouse_name": "Тестовый склад",
            "city": "Москва",
            "region": "Московская область"
        }
    })


@app.post("/v3/posting/fbs/list")
async def fbs_list(request: dict, client_id: str = Header(...), api_key: str = Header(...)):
    """Мок для получения списка отправлений"""
    # Простая проверка авторизации
    if client_id != "test_client_id" or api_key != "test_api_key":
        raise HTTPException(status_code=401, detail="Unauthorized")

    filter_data = request.get("filter", {})
    since = filter_data.get("since", "2024-01-01T00:00:00Z")
    to = filter_data.get("to", "2024-12-31T23:59:59Z")

    offset = request.get("offset", 0)
    limit = request.get("limit", 10)

    # Фильтрация по статусу
    filtered = MOCK_POSTINGS
    if status_filter := filter_data.get("status"):
        filtered = [p for p in filtered if p["status"] == status_filter]

    # Применяем пагинацию
    end_idx = offset + limit
    result = filtered[offset:end_idx]

    return {
        "result": {
            "postings": result,
            "has_next": end_idx < len(filtered)
        }
    }


@app.post("/v1/carriage/approve")
async def carriage_approve(request: dict, client_id: str = Header(...), api_key: str = Header(...)):
    """Мок для подтверждения отгрузки"""
    if client_id != "test_client_id" or api_key != "test_api_key":
        raise HTTPException(status_code=401, detail="Unauthorized")

    posting_number = request.get("posting_number")

    if not posting_number:
        raise HTTPException(status_code=400, detail="No posting_number")

    # Ищем отправление
    for posting in MOCK_POSTINGS:
        if posting["posting_number"] == posting_number:
            if posting["status"] == "awaiting_packaging":
                # Меняем статус
                posting["status"] = "awaiting_deliver"
                return {
                    "result": "approved",
                    "posting_number": posting_number
                }
            else:
                raise HTTPException(status_code=400, detail=f"Wrong status: {posting['status']}")

    raise HTTPException(status_code=404, detail="Posting not found")


@app.get("/health")
async def health():
    return {"status": "healthy", "postings_count": len(MOCK_POSTINGS)}


@app.get("/")
async def root():
    return {
        "service": "Simple Mock Ozon API",
        "endpoints": ["/v3/posting/fbs/list", "/v1/carriage/approve", "/health"],
        "auth": {"client_id": "test_client_id", "api_key": "test_api_key"}
    }


if __name__ == "__main__":
    print("🚀 Запуск Simple Mock Ozon Server...")
    print("📡 http://localhost:8000")
    print("🔑 Client-Id: test_client_id")
    print("🔑 Api-Key: test_api_key")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
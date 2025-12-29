import uuid
import json
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Header, Response
from src.models.schemas import FBORequest
from src.services.service_factory import OzonServiceFactory
from src.models.enums import ServiceType

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/fbo", tags=["FBO"])


@router.post("/postings", summary="Получение FBO отправлений для 1С")
async def get_fbo_postings(
        request: FBORequest,
        client_id: Optional[str] = Header(None, alias="Client-Id"),
        api_key: Optional[str] = Header(None, alias="Api-Key")
):
    """Основной FBO эндпоинт"""
    request_id = str(uuid.uuid4())[:8]
    logger.info(f"[{request_id}] FBO request: {request.period_from} - {request.period_to}")

    # Валидация заголовков
    if not client_id or not api_key:
        raise HTTPException(
            status_code=401,
            detail="Укажите Client-Id и Api-Key в заголовках"
        )

    # Валидация периода
    try:
        period_from = datetime.fromisoformat(request.period_from.replace('Z', '+00:00'))
        period_to = datetime.fromisoformat(request.period_to.replace('Z', '+00:00'))

        if period_from > period_to:
            raise HTTPException(
                status_code=400,
                detail="Начало периода позже окончания"
            )

        period_days = (period_to - period_from).days
        if period_days > 30:
            raise HTTPException(
                status_code=400,
                detail="Период не может превышать 30 дней"
            )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Неверный формат даты: {e}"
        )

    # Создание сервиса
    service = OzonServiceFactory.create_service(
        client_id=client_id.strip(),
        api_key=api_key.strip(),
        service_type=ServiceType.FBO,
        request_id=request_id
    )

    all_postings = []
    total_postings = 0
    errors = []

    try:
        # Получение данных
        async with service:
            async for posting_batch in service.stream_postings(
                    period_from=period_from,
                    period_to=period_to
            ):
                for posting in posting_batch:
                    if isinstance(posting, dict) and "posting_number" in posting:
                        all_postings.append(posting)
                    else:
                        errors.append({
                            "error": "Invalid posting format",
                            "data": str(posting)[:200]
                        })

                total_postings += len(posting_batch)

        # Формируем ответ
        response_dict = {
            "success": True,
            "message": "FBO данные успешно получены",
            "timestamp": datetime.now().isoformat(),
            "service_type": "FBO",
            "data": {
                "отправления": all_postings,
                "статистика": {
                    "всего_получено": total_postings,
                    "успешно_обработано": len(all_postings),
                    "ошибок_трансформации": len(errors)
                }
            },
            "metadata": {
                "request_id": request_id,
                "period": {
                    "from": request.period_from,
                    "to": request.period_to
                },
                "client_id": client_id[:8] + "..." if len(client_id) > 8 else client_id,
                "api_version": service.get_api_version()
            },
            "errors": errors if errors else []
        }

        # Сериализация
        json_str = json.dumps(
            response_dict,
            ensure_ascii=False,
            default=str,
            indent=None,
            separators=(',', ':'),
            allow_nan=False
        )

        return Response(
            content=json_str,
            media_type="application/json; charset=utf-8",
            status_code=200
        )

    except Exception as e:
        logger.error(f"[{request_id}] FBO critical error: {e}", exc_info=True)

        error_dict = {
            "success": False,
            "message": "FBO processing error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
            "service_type": "FBO",
            "data": None,
            "metadata": {"request_id": request_id},
            "errors": [{"message": str(e), "type": "critical"}]
        }

        error_json = json.dumps(error_dict, ensure_ascii=False, default=str)

        return Response(
            content=error_json,
            media_type="application/json; charset=utf-8",
            status_code=500
        )
from fastapi import FastAPI, APIRouter, HTTPException, Header, Response, Body
from fastapi.middleware.cors import CORSMiddleware
import uuid
import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

from config import settings
from src.api.fbs_router import router
from src.fbs.approval_service import FBSApprovalService
from src.models.enums import ServiceType
from src.models.schemas import FBORequest, FBSRequest, FBSApproveRequest
from src.services.service_factory import OzonServiceFactory

# Настройка логирования
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Создаем приложение
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API для интеграции 1С с Ozon Marketplace",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ Вспомогательные функции ============
def validate_headers(client_id: Optional[str], api_key: Optional[str]) -> None:
    """Проверка заголовков авторизации"""
    if not client_id or not api_key:
        raise HTTPException(
            status_code=401,
            detail="Укажите Client-Id и Api-Key в заголовках"
        )


def validate_period(period_from: str, period_to: str) -> tuple[datetime, datetime]:
    """Валидация периода"""
    try:
        from_dt = datetime.fromisoformat(period_from.replace('Z', '+00:00'))
        to_dt = datetime.fromisoformat(period_to.replace('Z', '+00:00'))

        if from_dt > to_dt:
            raise HTTPException(
                status_code=400,
                detail="Начало периода позже окончания"
            )

        period_days = (to_dt - from_dt).days
        if period_days > 30:
            raise HTTPException(
                status_code=400,
                detail="Период не может превышать 30 дней"
            )

        return from_dt, to_dt

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Неверный формат даты: {e}"
        )


def create_response(
        success: bool,
        message: str,
        service_type: str,
        data: Optional[Dict] = None,
        metadata: Optional[Dict] = None,
        errors: Optional[List] = None,
        status_code: int = 200
) -> Response:
    """Создание стандартизированного ответа"""
    response_data = {
        "success": success,
        "message": message,
        "timestamp": datetime.now().isoformat(),
        "service_type": service_type,
        "data": data or {},
        "metadata": metadata or {},
        "errors": errors or []
    }

    json_str = json.dumps(
        response_data,
        ensure_ascii=False,
        default=str,
        indent=None,
        separators=(',', ':'),
        allow_nan=False
    )

    return Response(
        content=json_str,
        media_type="application/json; charset=utf-8",
        status_code=status_code
    )


# ============ Эндпоинты ============
@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "API для интеграции 1С с Ozon Marketplace",
        "modules": ["FBO", "FBS"],
        "endpoints": {
            "health": "/health",
            "status": "/status",
            "fbo_postings": "/fbo/postings",
            "fbs_postings": "/fbs/postings",
            "fbs_approve": "/fbs/approve",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }


@app.get("/health")
async def health():
    """Проверка здоровья сервиса"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/status")
async def status():
    """Статус сервиса"""
    return {
        "status": "active",
        "timestamp": datetime.now().isoformat(),
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "api_url": settings.OZON_API_URL
    }


# FBO эндпоинты
@app.post("/fbo/postings", summary="Получение FBO отправлений")
async def get_fbo_postings(
        request: FBORequest,
        client_id: Optional[str] = Header(None, alias="Client-Id"),
        api_key: Optional[str] = Header(None, alias="Api-Key")
):
    """Получение FBO отправлений для 1С"""
    request_id = str(uuid.uuid4())[:8]
    logger.info(f"[{request_id}] FBO request: {request.period_from} - {request.period_to}")

    try:
        # Валидация заголовков
        validate_headers(client_id, api_key)

        # Валидация периода
        from_dt, to_dt = validate_period(request.period_from, request.period_to)

        # Здесь будет реальная логика FBO
        # Пока возвращаем заглушку

        metadata = {
            "request_id": request_id,
            "period": {
                "from": request.period_from,
                "to": request.period_to
            },
            "client_id": client_id[:8] + "..." if client_id and len(client_id) > 8 else client_id,
            "processing_time_ms": 100
        }

        data = {
            "отправления": [
                {
                    "posting_number": "FBO-001",
                    "order_number": "ORDER-001",
                    "status": "delivered",
                    "status_ru": "Доставлено",
                    "created_at": "2024-01-01T10:00:00+03:00",
                    "товары": [
                        {
                            "line_number": 1,
                            "sku": 123456,
                            "name": "Тестовый товар",
                            "quantity": 1,
                            "price": 1000.0,
                            "total": 1000.0
                        }
                    ]
                }
            ],
            "статистика": {
                "всего_получено": 1,
                "успешно_обработано": 1,
                "ошибок_трансформации": 0
            }
        }

        return create_response(
            success=True,
            message="FBO данные успешно получены",
            service_type="FBO",
            data=data,
            metadata=metadata
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{request_id}] FBO critical error: {e}", exc_info=True)
        return create_response(
            success=False,
            message="Ошибка обработки FBO запроса",
            service_type="FBO",
            errors=[{"message": str(e), "type": "critical"}],
            status_code=500
        )


# FBS эндпоинты
async def get_fbs_postings(
        request: FBSRequest,
        client_id: Optional[str] = Header(None, alias="Client-Id"),
        api_key: Optional[str] = Header(None, alias="Api-Key"),
        status: Optional[str] = Header(None, alias="Status"),
):
    """Получение FBS отправлений (БЕЗ автоматического подтверждения)"""
    request_id = str(uuid.uuid4())[:8]

    logger.info(f"[{request_id}] FBS request from {client_id[:8]}...")
    logger.info(f"[{request_id}] Header 'Status': {status}")

    # Валидация обязательных заголовков
    if not client_id or not api_key:
        raise HTTPException(
            status_code=401,
            detail="Укажите Client-Id и Api-Key в заголовках"
        )

    # Парсим и валидируем статус
    parsed_status = None

    if status:
        status = status.strip().strip('"\'')
        from src.models.enums import FBSStatus
        valid_statuses = [s.value for s in FBSStatus]

        if status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Неверный статус: '{status}'. Допустимые: {valid_statuses}"
            )

        parsed_status = status
        logger.info(f"[{request_id}] Using status filter: {status}")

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
        service_type=ServiceType.FBS,
        request_id=request_id
    )

    all_postings = []
    total_postings = 0
    errors = []

    try:
        # Получение данных БЕЗ auto_confirm
        async with service:
            async for posting_batch in service.stream_postings(
                    period_from=period_from,
                    period_to=period_to,
                    status_filter=parsed_status,
                    require_details=request.require_full_details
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
            "message": "FBS данные успешно получены",
            "timestamp": datetime.now().isoformat(),
            "service_type": "FBS",
            "data": {
                "отправления": all_postings,
                "статистика": {
                    "всего_получено": total_postings,
                    "успешно_обработано": len(all_postings),
                    "ошибок_трансформации": len(errors),
                    "фильтр_статуса": status if status else "не применен"
                }
            },
            "metadata": {
                "request_id": request_id,
                "period": {
                    "from": request.period_from,
                    "to": request.period_to
                },
                "client_id": client_id[:8] + "..." if len(client_id) > 8 else client_id,
                "api_version": service.get_api_version(),
                "status_filter": status,
                "auto_confirm_applied": False  # Всегда False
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
        logger.error(f"[{request_id}] FBS critical error: {e}", exc_info=True)

        error_dict = {
            "success": False,
            "message": "FBS processing error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
            "service_type": "FBS",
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


# @router.post("/approve", summary="Подтверждение FBS отгрузки")
# async def approve_fbs_posting(
#         request: FBSApproveRequest,
#         client_id: Optional[str] = Header(None, alias="Client-Id"),
#         api_key: Optional[str] = Header(None, alias="Api-Key")
# ):
#     """Отдельный эндпоинт для подтверждения отгрузки после создания документа в 1С"""
#     request_id = str(uuid.uuid4())[:8]
#
#     logger.info(f"[{request_id}] FBS approve request for posting {request.posting_number}")
#
#     # Валидация обязательных заголовков
#     if not client_id or not api_key:
#         raise HTTPException(
#             status_code=401,
#             detail="Укажите Client-Id и Api-Key в заголовках"
#         )
#
#     # Валидация данных
#     if not request.posting_number:
#         raise HTTPException(
#             status_code=400,
#             detail="Не указан номер отправления"
#         )
#
#     if not request.packages_data:
#         raise HTTPException(
#             status_code=400,
#             detail="Не указаны данные упаковок"
#         )
#
#     # Создаем сервис подтверждения
#     approval_service = FBSApprovalService(
#         client_id=client_id.strip(),
#         api_key=api_key.strip()
#     )
#
#     try:
#         # Подтверждаем отгрузку
#         async with approval_service:
#             result = await approval_service.approve_single_posting(
#                 posting_number=request.posting_number,
#                 packages=request.packages_data
#             )
#
#         # Формируем ответ
#         response_dict = {
#             "success": result["success"],
#             "message": "Отгрузка подтверждена" if result["success"] else "Ошибка подтверждения",
#             "timestamp": datetime.now().isoformat(),
#             "service_type": "FBS_APPROVE",
#             "data": {
#                 "результат_подтверждения": result
#             },
#             "metadata": {
#                 "request_id": request_id,
#                 "posting_number": request.posting_number,
#                 "client_id": client_id[:8] + "..." if len(client_id) > 8 else client_id
#             },
#             "errors": [{"message": result["error"]}] if not result["success"] and "error" in result else []
#         }
#
#         status_code = 200 if result["success"] else 400
#
#         return Response(
#             content=json.dumps(response_dict, ensure_ascii=False, default=str),
#             media_type="application/json; charset=utf-8",
#             status_code=status_code
#         )
#
#     except Exception as e:
#         logger.error(f"[{request_id}] FBS approve error: {e}", exc_info=True)
#
#         error_dict = {
#             "success": False,
#             "message": "Ошибка при подтверждении отгрузки",
#             "error": str(e),
#             "timestamp": datetime.now().isoformat(),
#             "service_type": "FBS_APPROVE",
#             "data": None,
#             "metadata": {
#                 "request_id": request_id,
#                 "posting_number": request.posting_number
#             },
#             "errors": [{"message": str(e), "type": "critical"}]
#         }
#
#         return Response(
#             content=json.dumps(error_dict, ensure_ascii=False, default=str),
#             media_type="application/json; charset=utf-8",
#             status_code=500
#         )
#
#
# @router.post("/approve/batch", summary="Массовое подтверждение FBS отгрузок")
# async def batch_approve_fbs_postings(
#         requests: List[FBSApproveRequest],
#         client_id: Optional[str] = Header(None, alias="Client-Id"),
#         api_key: Optional[str] = Header(None, alias="Api-Key")
# ):
#     """Массовое подтверждение нескольких отгрузок"""
#     request_id = str(uuid.uuid4())[:8]
#
#     logger.info(f"[{request_id}] FBS batch approve for {len(requests)} postings")
#
#     # Валидация обязательных заголовков
#     if not client_id or not api_key:
#         raise HTTPException(
#             status_code=401,
#             detail="Укажите Client-Id и Api-Key в заголовках"
#         )
#
#     # Подготавливаем данные для batch
#     approvals_list = []
#     for req in requests:
#         if req.posting_number and req.packages_data:
#             approvals_list.append({
#                 "posting_number": req.posting_number,
#                 "packages": req.packages_data
#             })
#
#     if not approvals_list:
#         raise HTTPException(
#             status_code=400,
#             detail="Нет данных для подтверждения"
#         )
#
#     # Создаем сервис подтверждения
#     approval_service = FBSApprovalService(
#         client_id=client_id.strip(),
#         api_key=api_key.strip()
#     )
#
#     try:
#         # Подтверждаем отгрузки
#         async with approval_service:
#             result = await approval_service.batch_approve_postings(approvals_list)
#
#         # Формируем ответ
#         response_dict = {
#             "success": result["failed"] == 0,  # Успешно если все подтвердились
#             "message": f"Подтверждено {result['successful']} из {result['total']} отгрузок",
#             "timestamp": datetime.now().isoformat(),
#             "service_type": "FBS_APPROVE_BATCH",
#             "data": {
#                 "результаты_подтверждения": result
#             },
#             "metadata": {
#                 "request_id": request_id,
#                 "total_postings": result["total"],
#                 "successful": result["successful"],
#                 "failed": result["failed"],
#                 "client_id": client_id[:8] + "..." if len(client_id) > 8 else client_id
#             }
#         }
#
#         status_code = 200 if result["failed"] == 0 else 207  # Multi-Status если есть ошибки
#
#         return Response(
#             content=json.dumps(response_dict, ensure_ascii=False, default=str),
#             media_type="application/json; charset=utf-8",
#             status_code=status_code
#         )
#
#     except Exception as e:
#         logger.error(f"[{request_id}] FBS batch approve error: {e}", exc_info=True)
#
#         error_dict = {
#             "success": False,
#             "message": "Ошибка при массовом подтверждении отгрузок",
#             "error": str(e),
#             "timestamp": datetime.now().isoformat(),
#             "service_type": "FBS_APPROVE_BATCH",
#             "data": None,
#             "metadata": {
#                 "request_id": request_id,
#                 "total_postings": len(approvals_list)
#             },
#             "errors": [{"message": str(e), "type": "critical"}]
#         }
#
#         return Response(
#             content=json.dumps(error_dict, ensure_ascii=False, default=str),
#             media_type="application/json; charset=utf-8",
#             status_code=500
#         )

# ============ Запуск сервера ============
if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Server will run on http://{settings.HOST}:{settings.PORT}")
    logger.info(f"API documentation: http://localhost:{settings.PORT}/docs")

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
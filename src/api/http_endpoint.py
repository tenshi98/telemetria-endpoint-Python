"""
Endpoint HTTP POST para la recepción de datos de telemetría.

Aplicación FastAPI que recibe datos de telemetría mediante solicitudes POST.
"""

import asyncio
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from typing import Dict, Any

from config.settings import REQUEST_DELAY_MS, RATE_LIMIT_CONFIG
from src.models.telemetry import TelemetryData
from src.database.mysql_adapter import MySQLAdapter
from src.database.redis_manager import RedisManager
from src.services.telemetry_processor import TelemetryProcessor
from src.services.rate_limiter import RateLimiter
from src.utils.logger import get_app_logger
from src.utils.validators import extract_ip_address

logger = get_app_logger()

# Inicializar aplicación FastAPI
app = FastAPI(
    title="Telemetry Endpoint API",
    description="API para recibir y procesar datos de telemetría",
    version="1.0.0"
)

# Instancias globales (inicializadas al arrancar)
db_adapter: MySQLAdapter = None
redis_manager: RedisManager = None
telemetry_processor: TelemetryProcessor = None
rate_limiter: RateLimiter = None


@app.on_event("startup")
async def startup_event():
    """Inicializar conexiones de base de datos y servicios al arrancar."""
    global db_adapter, redis_manager, telemetry_processor, rate_limiter

    logger.info("Iniciando endpoint HTTP de telemetría...")

    try:
        # Inicializar adaptador de base de datos
        db_adapter = MySQLAdapter()
        db_adapter.connect()
        logger.info("Conexión MySQL establecida")

        # Inicializar gestor de Redis
        redis_manager = RedisManager()
        redis_manager.connect()
        logger.info("Conexión Redis establecida")

        # Inicializar procesador de telemetría
        telemetry_processor = TelemetryProcessor(db_adapter, redis_manager)
        logger.info("Procesador de telemetría inicializado")

        # Inicializar limitador de tasa
        rate_limiter = RateLimiter(
            redis_manager,
            RATE_LIMIT_CONFIG['requests'],
            RATE_LIMIT_CONFIG['window']
        )
        logger.info("Limitador de tasa inicializado")

        logger.info("Endpoint HTTP de telemetría iniciado exitosamente")

    except Exception as e:
        logger.error(f"Error al iniciar endpoint HTTP: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Limpiar conexiones al apagar."""
    logger.info("Apagando endpoint HTTP de telemetría...")

    if db_adapter:
        db_adapter.disconnect()

    if redis_manager:
        redis_manager.disconnect()

    logger.info("Endpoint HTTP de telemetría apagado")


@app.get("/")
async def root():
    """Endpoint raíz - verificación de salud."""
    return {
        "service": "API de Endpoint de Telemetría",
        "status": "ejecutando",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Endpoint de verificación de salud."""
    db_status = db_adapter.is_connected() if db_adapter else False
    redis_status = redis_manager.is_connected() if redis_manager else False

    if db_status and redis_status:
        return {
            "status": "saludable",
            "database": "conectada",
            "redis": "conectado"
        }
    else:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "no saludable",
                "database": "conectada" if db_status else "desconectada",
                "redis": "conectado" if redis_status else "desconectado"
            }
        )


@app.post("/telemetry")
async def receive_telemetry(request: Request) -> Dict[str, Any]:
    """
    Recibir y procesar datos de telemetría mediante POST.

    Cuerpo JSON esperado:
    {
        "Identificador": "DEVICE001",
        "Latitud": -34.603722,
        "Longitud": -58.381592,
        "Sensor_1": 23.5,  // opcional
        "Sensor_2": 45.2,  // opcional
        ...
    }

    Returns:
        Respuesta JSON con estado de éxito y mensaje
    """
    # Extraer IP del cliente
    client_ip = extract_ip_address(dict(request.headers))

    try:
        # Parsear cuerpo de la solicitud
        body = await request.json()

        # Validar datos usando modelo Pydantic
        try:
            telemetry_data = TelemetryData(**body)
        except ValidationError as e:
            logger.warning(f"Error de validación desde {client_ip}: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Datos de telemetría inválidos: {str(e)}"
            )

        # Verificar límite de tasa
        if not rate_limiter.is_allowed(telemetry_data.Identificador):
            logger.warning(f"Límite de tasa excedido para {telemetry_data.Identificador} desde {client_ip}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Límite de tasa excedido. Por favor intente nuevamente más tarde."
            )

        # Procesar datos de telemetría
        success, message = telemetry_processor.process(telemetry_data, client_ip)

        # Agregar retraso para evitar sobrecarga del servidor
        if REQUEST_DELAY_MS > 0:
            await asyncio.sleep(REQUEST_DELAY_MS / 1000.0)

        if success:
            return {
                "status": "éxito",
                "message": message,
                "identificador": telemetry_data.Identificador
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inesperado procesando telemetría desde {client_ip}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor procesando datos de telemetría"
        )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Manejador global de excepciones."""
    logger.error(f"Excepción no manejada: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Error interno del servidor"}
    )

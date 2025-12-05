#!/usr/bin/env python3
"""
Punto de entrada del servidor HTTP.

Inicia el servidor HTTP FastAPI para recibir datos de telemetría mediante solicitudes POST.
"""

import uvicorn
from config.settings import HTTP_CONFIG
from src.utils.logger import get_app_logger

logger = get_app_logger()


def main():
    """Iniciar servidor HTTP."""
    logger.info("=" * 60)
    logger.info("Iniciando Servidor HTTP de Telemetría")
    logger.info("=" * 60)
    logger.info(f"Host: {HTTP_CONFIG['host']}")
    logger.info(f"Port: {HTTP_CONFIG['port']}")
    logger.info("=" * 60)

    try:
        uvicorn.run(
            "src.api.http_endpoint:app",
            host=HTTP_CONFIG['host'],
            port=HTTP_CONFIG['port'],
            reload=HTTP_CONFIG['reload'],
            log_level="info"
        )
    except Exception as e:
        logger.error(f"Error al iniciar servidor HTTP: {e}")
        raise


if __name__ == "__main__":
    main()

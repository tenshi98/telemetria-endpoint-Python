"""
Configuración de logging y utilidades.

Este módulo provee configuración de logging centralizada con múltiples manejadores:
- Log de aplicación (operaciones generales)
- Logs por dispositivo (datos de telemetría por dispositivo)
- Log de solicitudes inválidas (solicitudes con campos requeridos faltantes)
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional
from config.settings import LOG_CONFIG


class TelemetryLogger:
    """
    Logger centralizado para el endpoint de telemetría.

    Provee métodos para registrar en diferentes destinos según el contexto.
    """

    _app_logger: Optional[logging.Logger] = None
    _invalid_logger: Optional[logging.Logger] = None
    _device_loggers: dict[str, logging.Logger] = {}

    @classmethod
    def _setup_handler(cls, filepath: Path, max_bytes: int, backup_count: int) -> RotatingFileHandler:
        """
        Crear un manejador de archivo rotativo con formato estándar.

        Args:
            filepath: Ruta al archivo de log
            max_bytes: Tamaño máximo del archivo de log antes de rotación
            backup_count: Número de archivos de respaldo a mantener

        Returns:
            RotatingFileHandler configurado
        """
        handler = RotatingFileHandler(
            filepath,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        formatter = logging.Formatter(
            LOG_CONFIG['format'],
            datefmt=LOG_CONFIG['date_format']
        )
        handler.setFormatter(formatter)
        return handler

    @classmethod
    def get_app_logger(cls) -> logging.Logger:
        """
        Obtener el logger principal de la aplicación.

        Registra eventos generales de la aplicación, advertencias y errores.

        Returns:
            Instancia del logger de aplicación
        """
        if cls._app_logger is None:
            cls._app_logger = logging.getLogger('telemetry_app')
            cls._app_logger.setLevel(LOG_CONFIG['level'])

            # Manejador de archivo
            file_handler = cls._setup_handler(
                LOG_CONFIG['dir'] / 'app.log',
                LOG_CONFIG['max_bytes'],
                LOG_CONFIG['backup_count']
            )
            cls._app_logger.addHandler(file_handler)

            # Manejador de consola para desarrollo
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(logging.Formatter(LOG_CONFIG['format']))
            cls._app_logger.addHandler(console_handler)

            cls._app_logger.info("Logger de aplicación inicializado")

        return cls._app_logger

    @classmethod
    def get_device_logger(cls, identificador: str) -> logging.Logger:
        """
        Obtener un logger para un dispositivo específico.

        Crea un archivo de log separado para cada dispositivo para rastrear sus datos de telemetría.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            Instancia del logger específico del dispositivo
        """
        if identificador not in cls._device_loggers:
            logger = logging.getLogger(f'device_{identificador}')
            logger.setLevel(LOG_CONFIG['level'])

            # Crear archivo de log específico del dispositivo
            device_log_dir = LOG_CONFIG['dir'] / 'devices'
            device_log_dir.mkdir(exist_ok=True)

            file_handler = cls._setup_handler(
                device_log_dir / f'{identificador}.log',
                LOG_CONFIG['max_bytes'],
                LOG_CONFIG['backup_count']
            )
            logger.addHandler(file_handler)

            cls._device_loggers[identificador] = logger
            logger.info(f"Logger de dispositivo inicializado para {identificador}")

        return cls._device_loggers[identificador]

    @classmethod
    def get_invalid_logger(cls) -> logging.Logger:
        """
        Obtener el logger para solicitudes inválidas.

        Registra solicitudes que tienen campos requeridos faltantes (identificador, latitud, longitud).
        Incluye información de dirección IP.

        Returns:
            Instancia del logger de solicitudes inválidas
        """
        if cls._invalid_logger is None:
            cls._invalid_logger = logging.getLogger('invalid_requests')
            cls._invalid_logger.setLevel(logging.WARNING)

            file_handler = cls._setup_handler(
                LOG_CONFIG['dir'] / 'invalid_requests.log',
                LOG_CONFIG['max_bytes'],
                LOG_CONFIG['backup_count']
            )
            cls._invalid_logger.addHandler(file_handler)

            cls._invalid_logger.info("Logger de solicitudes inválidas inicializado")

        return cls._invalid_logger


# Funciones de conveniencia para acceso fácil
def get_app_logger() -> logging.Logger:
    """Obtener el logger principal de la aplicación."""
    return TelemetryLogger.get_app_logger()


def get_device_logger(identificador: str) -> logging.Logger:
    """Obtener un logger específico de dispositivo."""
    return TelemetryLogger.get_device_logger(identificador)


def get_invalid_logger() -> logging.Logger:
    """Obtener el logger de solicitudes inválidas."""
    return TelemetryLogger.get_invalid_logger()

"""
Interfaz abstracta del adaptador de base de datos.

Define el contrato para las operaciones de base de datos, permitiendo una migración fácil
a diferentes sistemas de bases de datos (PostgreSQL, SQL Server, etc.).
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime
from src.models.telemetry import DeviceInfo, TelemetryData, ErrorLog


class DatabaseAdapter(ABC):
    """
    Clase base abstracta para adaptadores de base de datos.

    Implementar esta interfaz para soportar diferentes sistemas de bases de datos.
    """

    @abstractmethod
    def connect(self) -> None:
        """
        Establecer conexión a la base de datos.

        Raises:
            Exception: Si la conexión falla
        """
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """
        Cerrar conexión de base de datos y limpiar recursos.
        """
        pass

    @abstractmethod
    def get_device(self, identificador: str) -> Optional[DeviceInfo]:
        """
        Recuperar información del dispositivo por identificador.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            DeviceInfo si se encuentra, None en caso contrario
        """
        pass

    @abstractmethod
    def save_telemetry_data(
        self,
        id_telemetria: int,
        data: TelemetryData,
        distancia: Optional[float] = None
    ) -> bool:
        """
        Guardar datos de telemetría en la base de datos.

        Args:
            id_telemetria: ID del dispositivo
            data: Datos de telemetría a guardar
            distancia: Distancia calculada desde la última posición

        Returns:
            True si es exitoso, False en caso contrario
        """
        pass

    @abstractmethod
    def save_error(self, error: ErrorLog) -> bool:
        """
        Guardar registro de error en la base de datos.

        Args:
            error: Datos del registro de error

        Returns:
            True si es exitoso, False en caso contrario
        """
        pass

    @abstractmethod
    def update_device_connection(
        self,
        id_telemetria: int,
        ultima_conexion: datetime,
        latitud: Optional[float] = None,
        longitud: Optional[float] = None
    ) -> bool:
        """
        Actualizar la hora de última conexión del dispositivo y opcionalmente las coordenadas.

        Args:
            id_telemetria: ID del dispositivo
            ultima_conexion: Nueva marca de tiempo de conexión
            latitud: Latitud opcional a actualizar
            longitud: Longitud opcional a actualizar

        Returns:
            True si es exitoso, False en caso contrario
        """
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """
        Verificar si la conexión a la base de datos está activa.

        Returns:
            True si está conectado, False en caso contrario
        """
        pass

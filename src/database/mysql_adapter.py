"""
Implementación del adaptador de base de datos MySQL.

Provee implementación específica de MySQL de la interfaz DatabaseAdapter.
Utiliza pooling de conexiones para mejor rendimiento.
"""

import mysql.connector
from mysql.connector import pooling, Error
from typing import Optional
from datetime import datetime
from decimal import Decimal

from config.settings import MYSQL_CONFIG
from src.database.base import DatabaseAdapter
from src.models.telemetry import DeviceInfo, TelemetryData, ErrorLog
from src.utils.logger import get_app_logger

logger = get_app_logger()


class MySQLAdapter(DatabaseAdapter):
    """
    Implementación MySQL de DatabaseAdapter.

    Utiliza pooling de conexiones para gestión eficiente de conexiones.
    """

    def __init__(self):
        """Inicializar adaptador MySQL con pool de conexiones."""
        self.pool: Optional[pooling.MySQLConnectionPool] = None
        self._connected = False

    def connect(self) -> None:
        """
        Establecer pool de conexiones a la base de datos MySQL.

        Raises:
            Exception: Si la conexión falla
        """
        try:
            self.pool = pooling.MySQLConnectionPool(
                pool_name=MYSQL_CONFIG['pool_name'],
                pool_size=MYSQL_CONFIG['pool_size'],
                host=MYSQL_CONFIG['host'],
                port=MYSQL_CONFIG['port'],
                database=MYSQL_CONFIG['database'],
                user=MYSQL_CONFIG['user'],
                password=MYSQL_CONFIG['password'],
                autocommit=MYSQL_CONFIG['autocommit'],
                raise_on_warnings=MYSQL_CONFIG['raise_on_warnings']
            )
            self._connected = True
            logger.info(f"Conectado a base de datos MySQL: {MYSQL_CONFIG['database']}")
        except Error as e:
            logger.error(f"Error al conectar a MySQL: {e}")
            raise

    def disconnect(self) -> None:
        """Cerrar todas las conexiones en el pool."""
        if self.pool:
            # Los pools de conexiones no tienen un método close directo
            # Las conexiones se cierran cuando salen del alcance
            self._connected = False
            logger.info("Pool de conexiones MySQL cerrado")

    def get_device(self, identificador: str) -> Optional[DeviceInfo]:
        """
        Recuperar información del dispositivo por identificador.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            DeviceInfo si se encuentra, None en caso contrario
        """
        if not self.pool:
            logger.error("Base de datos no conectada")
            return None

        connection = None
        cursor = None

        try:
            connection = self.pool.get_connection()
            cursor = connection.cursor(dictionary=True)

            query = """
                SELECT idTelemetria, Identificador, Nombre, 
                       UltimaConexion, TiempoFueraLinea
                FROM equipos_telemetria
                WHERE Identificador = %s
            """

            cursor.execute(query, (identificador,))
            result = cursor.fetchone()

            if result:
                logger.debug(f"Device found: {identificador}")
                return DeviceInfo(
                    idTelemetria=result['idTelemetria'],
                    Identificador=result['Identificador'],
                    Nombre=result['Nombre'],
                    UltimaConexion=result['UltimaConexion'],
                    TiempoFueraLinea=str(result['TiempoFueraLinea']),
                    Latitud=None,
                    Longitud=None
                )
            else:
                logger.debug(f"Device not found: {identificador}")
                return None

        except Error as e:
            logger.error(f"Error al recuperar dispositivo {identificador}: {e}")
            return None
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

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
        if not self.pool:
            logger.error("Base de datos no conectada")
            return False

        connection = None
        cursor = None

        try:
            connection = self.pool.get_connection()
            cursor = connection.cursor()

            query = """
                INSERT INTO equipos_telemetria_datos
                (idTelemetria, Latitud, Longitud, Distancia, 
                 Sensor_1, Sensor_2, Sensor_3, Sensor_4, Sensor_5)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            values = (
                id_telemetria,
                data.Latitud,
                data.Longitud,
                distancia,
                data.Sensor_1,
                data.Sensor_2,
                data.Sensor_3,
                data.Sensor_4,
                data.Sensor_5
            )

            cursor.execute(query, values)
            connection.commit()

            logger.info(f"Datos de telemetría guardados para dispositivo ID {id_telemetria}")
            return True

        except Error as e:
            logger.error(f"Error al guardar datos de telemetría: {e}")
            if connection:
                connection.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def save_error(self, error: ErrorLog) -> bool:
        """
        Guardar registro de error en la base de datos.

        Args:
            error: Datos del registro de error

        Returns:
            True si es exitoso, False en caso contrario
        """
        if not self.pool:
            logger.error("Base de datos no conectada")
            return False

        connection = None
        cursor = None

        try:
            connection = self.pool.get_connection()
            cursor = connection.cursor()

            query = """
                INSERT INTO equipos_telemetria_errores
                (idTelemetria, Identificador, Fecha, descripcion)
                VALUES (%s, %s, %s, %s)
            """

            values = (
                error.idTelemetria,
                error.Identificador,
                error.Fecha,
                error.descripcion
            )

            cursor.execute(query, values)
            connection.commit()

            logger.warning(f"Error registrado: {error.descripcion[:50]}...")
            return True

        except Error as e:
            logger.error(f"Error al guardar registro de error: {e}")
            if connection:
                connection.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def update_device_connection(
        self,
        id_telemetria: int,
        ultima_conexion: datetime,
        latitud: Optional[float] = None,
        longitud: Optional[float] = None
    ) -> bool:
        """
        Actualizar la hora de última conexión del dispositivo.

        Args:
            id_telemetria: ID del dispositivo
            ultima_conexion: Nueva marca de tiempo de conexión
            latitud: Latitud opcional (no usada en esta tabla)
            longitud: Longitud opcional (no usada en esta tabla)

        Returns:
            True si es exitoso, False en caso contrario
        """
        if not self.pool:
            logger.error("Base de datos no conectada")
            return False

        connection = None
        cursor = None

        try:
            connection = self.pool.get_connection()
            cursor = connection.cursor()

            query = """
                UPDATE equipos_telemetria
                SET UltimaConexion = %s
                WHERE idTelemetria = %s
            """

            cursor.execute(query, (ultima_conexion, id_telemetria))
            connection.commit()

            logger.debug(f"Updated connection time for device ID {id_telemetria}")
            return True

        except Error as e:
            logger.error(f"Error al actualizar conexión del dispositivo: {e}")
            if connection:
                connection.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def is_connected(self) -> bool:
        """
        Verificar si la conexión a la base de datos está activa.
    
        Returns:
            True si está conectado, False en caso contrario
        """
        return self._connected and self.pool is not None

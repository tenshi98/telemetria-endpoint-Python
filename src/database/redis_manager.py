"""
Gestor de conexiones Redis y operaciones de caché.

Provee gestión de conexiones Redis y caché de datos de dispositivos.
"""

import redis
import json
from typing import Optional
from datetime import datetime, timedelta
from decimal import Decimal

from config.settings import REDIS_CONFIG, REDIS_CACHE_TTL
from src.models.telemetry import DeviceInfo
from src.utils.logger import get_app_logger

logger = get_app_logger()


class RedisManager:
    """
    Gestor de conexión y caché de Redis.

    Maneja el caché de datos de dispositivos y operaciones de limitación de tasa.
    """

    def __init__(self):
        """Inicializar gestor de Redis."""
        self.client: Optional[redis.Redis] = None
        self._connected = False

    def connect(self) -> None:
        """
        Establecer conexión al servidor Redis.

        Raises:
            Exception: Si la conexión falla
        """
        try:
            self.client = redis.Redis(
                host=REDIS_CONFIG['host'],
                port=REDIS_CONFIG['port'],
                db=REDIS_CONFIG['db'],
                password=REDIS_CONFIG['password'],
                decode_responses=REDIS_CONFIG['decode_responses'],
                socket_connect_timeout=REDIS_CONFIG['socket_connect_timeout'],
                socket_timeout=REDIS_CONFIG['socket_timeout']
            )

            # Probar conexión
            self.client.ping()
            self._connected = True
            logger.info(f"Conectado a Redis: {REDIS_CONFIG['host']}:{REDIS_CONFIG['port']}")

        except redis.RedisError as e:
            logger.error(f"Error al conectar a Redis: {e}")
            raise

    def disconnect(self) -> None:
        """Cerrar conexión Redis."""
        if self.client:
            self.client.close()
            self._connected = False
            logger.info("Conexión Redis cerrada")

    def is_connected(self) -> bool:
        """
        Verificar si la conexión Redis está activa.

        Returns:
            True si está conectado, False en caso contrario
        """
        if not self.client:
            return False

        try:
            self.client.ping()
            return True
        except redis.RedisError:
            return False

    def get_device(self, identificador: str) -> Optional[DeviceInfo]:
        """
        Recuperar información del dispositivo desde el caché.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            DeviceInfo si se encuentra en caché, None en caso contrario
        """
        if not self.client:
            logger.error("Redis no conectado")
            return None

        try:
            key = f"device:{identificador}"
            data = self.client.get(key)

            if data:
                logger.debug(f"Device found in cache: {identificador}")
                device_dict = json.loads(data)

                # Convertir datetime de string de vuelta a objeto datetime
                device_dict['UltimaConexion'] = datetime.fromisoformat(
                    device_dict['UltimaConexion']
                )

                # Convertir campos Decimal
                if device_dict.get('Latitud'):
                    device_dict['Latitud'] = Decimal(str(device_dict['Latitud']))
                if device_dict.get('Longitud'):
                    device_dict['Longitud'] = Decimal(str(device_dict['Longitud']))

                return DeviceInfo(**device_dict)
            else:
                logger.debug(f"Device not found in cache: {identificador}")
                return None

        except (redis.RedisError, json.JSONDecodeError, ValueError) as e:
            logger.error(f"Error al recuperar dispositivo desde caché: {e}")
            return None

    def cache_device(self, device: DeviceInfo, ttl: Optional[int] = None) -> bool:
        """
        Cachear información del dispositivo en Redis.

        Args:
            device: Información del dispositivo a cachear
            ttl: Tiempo de vida en segundos (por defecto: REDIS_CACHE_TTL)

        Returns:
            True si es exitoso, False en caso contrario
        """
        if not self.client:
            logger.error("Redis no conectado")
            return False

        try:
            key = f"device:{device.Identificador}"

            # Convertir a diccionario y manejar tipos especiales
            device_dict = device.model_dump()
            device_dict['UltimaConexion'] = device.UltimaConexion.isoformat()

            # Convertir Decimal a float para serialización JSON
            if device_dict.get('Latitud'):
                device_dict['Latitud'] = float(device_dict['Latitud'])
            if device_dict.get('Longitud'):
                device_dict['Longitud'] = float(device_dict['Longitud'])

            data = json.dumps(device_dict)

            if ttl is None:
                ttl = REDIS_CACHE_TTL

            self.client.setex(key, ttl, data)
            logger.debug(f"Device cached: {device.Identificador} (TTL: {ttl}s)")
            return True

        except (redis.RedisError, TypeError) as e:
            logger.error(f"Error al cachear dispositivo: {e}")
            return False

    def update_device_location(
        self,
        identificador: str,
        latitud: float,
        longitud: float,
        ultima_conexion: datetime
    ) -> bool:
        """
        Actualizar ubicación del dispositivo y hora de última conexión en caché.

        Args:
            identificador: Identificador del dispositivo
            latitud: Nueva latitud
            longitud: Nueva longitud
            ultima_conexion: Nueva marca de tiempo de conexión

        Returns:
            True si es exitoso, False en caso contrario
        """
        if not self.client:
            logger.error("Redis no conectado")
            return False

        try:
            # Obtener datos del dispositivo existentes
            device = self.get_device(identificador)
            if not device:
                logger.warning(f"No se puede actualizar ubicación: dispositivo no en caché: {identificador}")
                return False

            # Actualizar campos
            device.Latitud = Decimal(str(latitud))
            device.Longitud = Decimal(str(longitud))
            device.UltimaConexion = ultima_conexion

            # Re-cachear con datos actualizados
            return self.cache_device(device)

        except Exception as e:
            logger.error(f"Error al actualizar ubicación del dispositivo: {e}")
            return False

    def invalidate_device(self, identificador: str) -> bool:
        """
        Eliminar dispositivo del caché.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            True si es exitoso, False en caso contrario
        """
        if not self.client:
            logger.error("Redis no conectado")
            return False

        try:
            key = f"device:{identificador}"
            self.client.delete(key)
            logger.debug(f"Device cache invalidated: {identificador}")
            return True

        except redis.RedisError as e:
            logger.error(f"Error al invalidar caché del dispositivo: {e}")
            return False

    def check_rate_limit(self, identificador: str, max_requests: int, window: int) -> bool:
        """
        Verificar si el dispositivo ha excedido el límite de tasa.

        Utiliza algoritmo de token bucket con Redis.

        Args:
            identificador: Identificador del dispositivo
            max_requests: Máximo de solicitudes permitidas en la ventana
            window: Ventana de tiempo en segundos

        Returns:
            True si la solicitud es permitida, False si se excedió el límite de tasa
        """
        if not self.client:
            logger.error("Redis no conectado")
            return True  # Permitir solicitud si Redis está caído

        try:
            key = f"ratelimit:{identificador}"

            # Incrementar contador
            current = self.client.incr(key)

            # Establecer expiración en la primera solicitud
            if current == 1:
                self.client.expire(key, window)

            if current > max_requests:
                logger.warning(f"Límite de tasa excedido para dispositivo: {identificador}")
                return False

            return True

        except redis.RedisError as e:
            logger.error(f"Error al verificar límite de tasa: {e}")
            return True  # Permitir solicitud si la operación Redis falla

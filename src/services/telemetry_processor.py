"""
Servicio de procesamiento de datos de telemetría.

Lógica de negocio principal para procesar datos de telemetría entrantes.
Maneja validación, caché, cálculo de distancia y registro de errores.
"""

from typing import Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal

from src.models.telemetry import TelemetryData, DeviceInfo, ErrorLog
from src.database.base import DatabaseAdapter
from src.database.redis_manager import RedisManager
from src.services.distance_calculator import calculate_distance
from src.utils.logger import get_app_logger, get_device_logger, get_invalid_logger
from src.utils.validators import validate_coordinates, validate_identificador

logger = get_app_logger()


class TelemetryProcessor:
    """
    Procesador principal de datos de telemetría.

    Orquesta todo el pipeline de procesamiento de datos de telemetría:
    1. Validar campos requeridos
    2. Buscar dispositivo (primero en caché, luego en base de datos)
    3. Validar tiempo fuera de línea
    4. Calcular distancia desde la última posición
    5. Guardar datos de telemetría
    6. Actualizar hora de conexión del dispositivo
    7. Actualizar caché
    """

    def __init__(self, db_adapter: DatabaseAdapter, redis_manager: RedisManager):
        """
        Inicializar procesador de telemetría.

        Args:
            db_adapter: Instancia del adaptador de base de datos
            redis_manager: Instancia del gestor de Redis
        """
        self.db = db_adapter
        self.redis = redis_manager

    def process(self, data: TelemetryData, client_ip: Optional[str] = None) -> Tuple[bool, str]:
        """
        Procesar datos de telemetría entrantes.

        Args:
            data: Datos de telemetría validados
            client_ip: Dirección IP del cliente (para registrar solicitudes inválidas)

        Returns:
            Tupla de (éxito, mensaje)
        """
        errors = []

        # Paso 1: Validar campos requeridos
        id_valid, id_error = validate_identificador(data.Identificador)
        coords_valid, coord_errors = validate_coordinates(
            float(data.Latitud) if data.Latitud else None,
            float(data.Longitud) if data.Longitud else None
        )

        # Registrar solicitudes inválidas (falta de campos requeridos)
        if not id_valid or not coords_valid:
            invalid_logger = get_invalid_logger()
            error_msg = f"Solicitud inválida desde IP {client_ip or 'desconocida'}: "

            if not id_valid:
                error_msg += f"{id_error}. "
            if not coords_valid:
                error_msg += f"{', '.join(coord_errors)}. "

            invalid_logger.warning(error_msg)

            # Si no hay identificador, no podemos continuar o registrar en logs específicos del dispositivo
            if not id_valid:
                return False, "Identificador es requerido"

        # Paso 2: Obtener información del dispositivo (primero caché, luego base de datos)
        device = self._get_device_info(data.Identificador)

        if not device:
            # El dispositivo no existe en la base de datos
            error_desc = f"Dispositivo con Identificador '{data.Identificador}' no existe en la base de datos"
            errors.append(error_desc)

            # Registrar error en la base de datos
            self._save_error(
                idTelemetria=None,
                identificador=data.Identificador,
                descripcion=error_desc
            )

            # Registrar en solicitudes inválidas
            invalid_logger = get_invalid_logger()
            invalid_logger.warning(f"{error_desc} (IP: {client_ip or 'desconocida'})")

            return False, error_desc

        # Obtener logger específico del dispositivo
        device_logger = get_device_logger(data.Identificador)
        device_logger.info(f"Procesando datos de telemetría: Lat={data.Latitud}, Lon={data.Longitud}")

        # Paso 3: Validar coordenadas (si el dispositivo existe pero faltan coordenadas)
        if not coords_valid:
            error_desc = f"Faltan coordenadas requeridas: {', '.join(coord_errors)}"
            errors.append(error_desc)

            self._save_error(
                idTelemetria=device.idTelemetria,
                identificador=data.Identificador,
                descripcion=error_desc
            )

            device_logger.warning(error_desc)
            return False, error_desc

        # Paso 4: Validar tiempo fuera de línea
        offline_error = self._check_offline_time(device)
        if offline_error:
            errors.append(offline_error)
            device_logger.warning(f"Validación de tiempo fuera de línea fallida: {offline_error}")

        # Paso 5: Calcular distancia desde la última posición
        distancia = None
        if device.Latitud is not None and device.Longitud is not None:
            distancia = calculate_distance(
                float(data.Latitud),
                float(data.Longitud),
                float(device.Latitud),
                float(device.Longitud)
            )
            device_logger.info(f"Distancia desde última posición: {distancia:.2f} metros")
        else:
            device_logger.info("No hay posición previa disponible, distancia no calculada")

        # Paso 6: Guardar datos de telemetría
        success = self.db.save_telemetry_data(
            device.idTelemetria,
            data,
            distancia
        )

        if not success:
            error_msg = "Error al guardar datos de telemetría en la base de datos"
            logger.error(error_msg)
            device_logger.error(error_msg)
            return False, error_msg

        device_logger.info("Datos de telemetría guardados exitosamente")

        # Paso 7: Actualizar hora de conexión del dispositivo
        now = datetime.now()
        self.db.update_device_connection(
            device.idTelemetria,
            now
        )

        # Paso 8: Actualizar caché con nueva ubicación y hora de conexión
        self.redis.update_device_location(
            data.Identificador,
            float(data.Latitud),
            float(data.Longitud),
            now
        )

        # Paso 9: Guardar errores concatenados si ocurrieron
        if errors:
            concatenated_errors = " | ".join(errors)
            self._save_error(
                idTelemetria=device.idTelemetria,
                identificador=data.Identificador,
                descripcion=concatenated_errors
            )

        return True, "Datos de telemetría procesados exitosamente"

    def _get_device_info(self, identificador: str) -> Optional[DeviceInfo]:
        """
        Obtener información del dispositivo desde caché o base de datos.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            DeviceInfo si se encuentra, None en caso contrario
        """
        # Intentar primero en caché
        device = self.redis.get_device(identificador)

        if device:
            logger.debug(f"Device found in cache: {identificador}")
            return device

        # Fallo de caché, consultar base de datos
        logger.debug(f"Cache miss, querying database for device: {identificador}")
        device = self.db.get_device(identificador)

        if device:
            # Cachear la información del dispositivo
            self.redis.cache_device(device)
            logger.debug(f"Device cached: {identificador}")

        return device

    def _check_offline_time(self, device: DeviceInfo) -> Optional[str]:
        """
        Verificar si el dispositivo ha estado fuera de línea más tiempo del permitido.

        Args:
            device: Información del dispositivo

        Returns:
            Mensaje de error si estuvo fuera de línea demasiado tiempo, None en caso contrario
        """
        try:
            # Parsear TiempoFueraLinea (formato: HH:MM:SS)
            time_parts = device.TiempoFueraLinea.split(':')
            hours = int(time_parts[0])
            minutes = int(time_parts[1])
            seconds = int(time_parts[2])

            offline_threshold = timedelta(hours=hours, minutes=minutes, seconds=seconds)

            # Calcular tiempo desde la última conexión
            now = datetime.now()
            time_since_last = now - device.UltimaConexion

            if time_since_last > offline_threshold:
                return (f"Dispositivo fuera de línea por {time_since_last}, "
                       f"excede el umbral de {offline_threshold}")

            return None

        except (ValueError, IndexError) as e:
            logger.error(f"Error al parsear TiempoFueraLinea: {e}")
            return None

    def _save_error(
        self,
        idTelemetria: Optional[int],
        identificador: Optional[str],
        descripcion: str
    ) -> None:
        """
        Guardar error en la base de datos.

        Args:
            idTelemetria: ID del dispositivo (si se conoce)
            identificador: Identificador del dispositivo (si se proporciona)
            descripcion: Descripción del error
        """
        error = ErrorLog(
            idTelemetria=idTelemetria,
            Identificador=identificador,
            Fecha=datetime.now(),
            descripcion=descripcion
        )

        self.db.save_error(error)

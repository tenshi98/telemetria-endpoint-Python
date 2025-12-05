"""
Servicio de limitación de tasa.

Implementa limitación de tasa usando algoritmo de token bucket de Redis.
"""

from typing import Optional
from src.database.redis_manager import RedisManager
from src.utils.logger import get_app_logger

logger = get_app_logger()


class RateLimiter:
    """
    Limitador de tasa usando algoritmo de token bucket respaldado por Redis.

    Limita el número de solicitudes por dispositivo dentro de una ventana de tiempo.
    """

    def __init__(self, redis_manager: RedisManager, max_requests: int, window: int):
        """
        Inicializar limitador de tasa.

        Args:
            redis_manager: Instancia del gestor de Redis
            max_requests: Máximo de solicitudes permitidas en la ventana
            window: Ventana de tiempo en segundos
        """
        self.redis_manager = redis_manager
        self.max_requests = max_requests
        self.window = window

    def is_allowed(self, identificador: str) -> bool:
        """
        Verificar si la solicitud está permitida para el dispositivo dado.

        Args:
            identificador: Identificador del dispositivo

        Returns:
            True si la solicitud está permitida, False si se excedió el límite de tasa
        """
        return self.redis_manager.check_rate_limit(
            identificador,
            self.max_requests,
            self.window
        )

    def get_remaining(self, identificador: str) -> Optional[int]:
        """
        Obtener solicitudes restantes para el dispositivo (característica opcional).

        Args:
            identificador: Identificador del dispositivo

        Returns:
            Número de solicitudes restantes, o None si no está disponible
        """
        # Esto podría implementarse verificando el contador actual
        # Por ahora, retornando None ya que no es crítico
        return None

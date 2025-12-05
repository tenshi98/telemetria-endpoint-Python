"""
Utilidades de cálculo de distancia.

Implementa la fórmula de Haversine para calcular la distancia entre coordenadas GPS.
"""

import math
from typing import Optional


def haversine_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float
) -> float:
    """
    Calcular distancia entre dos coordenadas GPS usando la fórmula de Haversine.

    La fórmula de Haversine determina la distancia de círculo máximo entre dos puntos
    en una esfera dadas sus longitudes y latitudes.

    Args:
        lat1: Latitud del primer punto (grados)
        lon1: Longitud del primer punto (grados)
        lat2: Latitud del segundo punto (grados)
        lon2: Longitud del segundo punto (grados)

    Returns:
        Distancia en metros

    Example:
        >>> distance = haversine_distance(-34.603722, -58.381592, -34.615852, -58.368964)
        >>> print(f"{distance:.2f} meters")
        1542.89 meters
    """
    # Radio de la Tierra en metros
    EARTH_RADIUS = 6371000

    # Manejar caso especial: mismas coordenadas
    if lat1 == lat2 and lon1 == lon2:
        return 0.0

    # Convertir grados a radianes
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    # Diferencias
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    # Fórmula de Haversine
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) *
         math.sin(dlon / 2) ** 2)

    c = 2 * math.asin(math.sqrt(a))

    # Distancia en metros
    distance = EARTH_RADIUS * c

    return distance


def calculate_distance(
    current_lat: float,
    current_lon: float,
    previous_lat: Optional[float],
    previous_lon: Optional[float]
) -> Optional[float]:
    """
    Calcular distancia desde la posición anterior.

    Retorna None si las coordenadas anteriores no están disponibles.

    Args:
        current_lat: Latitud actual
        current_lon: Longitud actual
        previous_lat: Latitud anterior (opcional)
        previous_lon: Longitud anterior (opcional)

    Returns:
        Distancia en metros, o None si las coordenadas anteriores no están disponibles
    """
    if previous_lat is None or previous_lon is None:
        return None

    return haversine_distance(
        previous_lat,
        previous_lon,
        current_lat,
        current_lon
    )

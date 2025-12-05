"""
Utilidades de validación de datos.

Provee funciones para validar datos de telemetría, coordenadas y direcciones IP.
"""

from typing import Optional
import re
from config.settings import VALIDATION_CONFIG


def validate_coordinates(latitud: Optional[float], longitud: Optional[float]) -> tuple[bool, list[str]]:
    """
    Validar coordenadas de latitud y longitud.

    Args:
        latitud: Valor de latitud
        longitud: Valor de longitud

    Returns:
        Tupla de (es_válido, mensajes_de_error)
    """
    errors = []

    if latitud is None:
        errors.append("Latitud es requerida")
    elif not (VALIDATION_CONFIG['latitude_min'] <= latitud <= VALIDATION_CONFIG['latitude_max']):
        errors.append(f"Latitud debe estar entre {VALIDATION_CONFIG['latitude_min']} y {VALIDATION_CONFIG['latitude_max']}")

    if longitud is None:
        errors.append("Longitud es requerida")
    elif not (VALIDATION_CONFIG['longitude_min'] <= longitud <= VALIDATION_CONFIG['longitude_max']):
        errors.append(f"Longitud debe estar entre {VALIDATION_CONFIG['longitude_min']} y {VALIDATION_CONFIG['longitude_max']}")

    return len(errors) == 0, errors


def validate_identificador(identificador: Optional[str]) -> tuple[bool, Optional[str]]:
    """
    Validar identificador del dispositivo.

    Args:
        identificador: Identificador del dispositivo

    Returns:
        Tupla de (es_válido, mensaje_de_error)
    """
    if not identificador:
        return False, "Identificador es requerido"

    if not isinstance(identificador, str):
        return False, "Identificador debe ser una cadena de texto"

    if len(identificador.strip()) == 0:
        return False, "Identificador no puede estar vacío"

    return True, None


def extract_ip_address(headers: dict) -> str:
    """
    Extraer dirección IP del cliente desde los encabezados de la solicitud.

    Verifica primero los encabezados X-Forwarded-For y X-Real-IP, recurre a la conexión directa.

    Args:
        headers: Diccionario de encabezados de la solicitud

    Returns:
        Dirección IP del cliente
    """
    # Verificar encabezado X-Forwarded-For (puede contener múltiples IPs)
    forwarded_for = headers.get('x-forwarded-for', headers.get('X-Forwarded-For'))
    if forwarded_for:
        # Tomar la primera IP en la cadena
        return forwarded_for.split(',')[0].strip()

    # Verificar encabezado X-Real-IP
    real_ip = headers.get('x-real-ip', headers.get('X-Real-IP'))
    if real_ip:
        return real_ip.strip()

    # Recurrir a conexión directa (será establecido por FastAPI)
    return headers.get('host', 'desconocida')


def is_valid_ip(ip: str) -> bool:
    """
    Validar formato de dirección IP (IPv4).

    Args:
        ip: Cadena de dirección IP

    Returns:
        True si es una dirección IPv4 válida
    """
    pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(pattern, ip):
        return False

    parts = ip.split('.')
    return all(0 <= int(part) <= 255 for part in parts)

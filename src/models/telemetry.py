"""
Modelos de datos de telemetría y esquemas de validación.

Define modelos Pydantic para validación y serialización de datos de telemetría.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime
from decimal import Decimal


class TelemetryData(BaseModel):
    """
    Modelo de datos de telemetría con validación.

    Campos requeridos:
        - Identificador: Identificador del dispositivo
        - Latitud: Coordenada de latitud
        - Longitud: Coordenada de longitud

    Campos opcionales:
        - Distancia: Distancia desde la última posición (calculada)
        - Sensor_1 hasta Sensor_5: Lecturas de sensores
    """

    Identificador: str = Field(..., min_length=1, max_length=255, description="Identificador del dispositivo")
    Latitud: Decimal = Field(..., ge=-90, le=90, description="Coordenada de latitud")
    Longitud: Decimal = Field(..., ge=-180, le=180, description="Coordenada de longitud")
    Distancia: Optional[Decimal] = Field(None, ge=0, description="Distancia en metros desde la última posición")
    Sensor_1: Optional[Decimal] = Field(None, description="Lectura del sensor 1")
    Sensor_2: Optional[Decimal] = Field(None, description="Lectura del sensor 2")
    Sensor_3: Optional[Decimal] = Field(None, description="Lectura del sensor 3")
    Sensor_4: Optional[Decimal] = Field(None, description="Lectura del sensor 4")
    Sensor_5: Optional[Decimal] = Field(None, description="Lectura del sensor 5")

    @field_validator('Identificador')
    @classmethod
    def validate_identificador(cls, v: str) -> str:
        """Validar que el identificador no esté vacío después de quitar espacios."""
        if not v.strip():
            raise ValueError('Identificador no puede estar vacío')
        return v.strip()

    class Config:
        """Configuración del modelo Pydantic."""
        json_schema_extra = {
            "example": {
                "Identificador": "DEVICE001",
                "Latitud": -34.603722,
                "Longitud": -58.381592,
                "Sensor_1": 23.5,
                "Sensor_2": 45.2
            }
        }


class DeviceInfo(BaseModel):
    """
    Modelo de información del dispositivo.

    Representa datos del dispositivo cacheados desde Redis o base de datos.
    """

    idTelemetria: int = Field(..., description="ID del dispositivo")
    Identificador: str = Field(..., description="Identificador del dispositivo")
    Nombre: str = Field(..., description="Nombre del dispositivo")
    UltimaConexion: datetime = Field(..., description="Marca de tiempo de última conexión")
    TiempoFueraLinea: str = Field(..., description="Umbral de tiempo fuera de línea (HH:MM:SS)")
    Latitud: Optional[Decimal] = Field(None, description="Última latitud conocida")
    Longitud: Optional[Decimal] = Field(None, description="Última longitud conocida")

    class Config:
        """Configuración del modelo Pydantic."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            Decimal: lambda v: float(v)
        }


class ErrorLog(BaseModel):
    """
    Modelo de registro de error para almacenamiento en base de datos.
    """

    idTelemetria: Optional[int] = Field(None, description="ID del dispositivo (si se conoce)")
    Identificador: Optional[str] = Field(None, description="Identificador del dispositivo (si se proporciona)")
    Fecha: datetime = Field(default_factory=datetime.now, description="Marca de tiempo del error")
    descripcion: str = Field(..., description="Descripción del error")

    class Config:
        """Configuración del modelo Pydantic."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

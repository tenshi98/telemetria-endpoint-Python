"""
Configuración principal del sistema de telemetría

Este módulo carga la configuración desde las variables de entorno mediante python-decouple.
Todas las configuraciones se pueden anular mediante el archivo .env o las variables de entorno.
"""

from decouple import config
from pathlib import Path

# Directorio Base
BASE_DIR = Path(__file__).resolve().parent.parent

# Configuración de Base de Datos MySQL
MYSQL_CONFIG = {
    'host':              config('MYSQL_HOST', default='localhost'),
    'port':              config('MYSQL_PORT', default=3306, cast=int),
    'database':          config('MYSQL_DATABASE', default='telemetria'),
    'user':              config('MYSQL_USER', default='root'),
    'password':          config('MYSQL_PASSWORD', default=''),
    'pool_size':         config('MYSQL_POOL_SIZE', default=5, cast=int),
    'pool_name':         'telemetry_pool',
    'autocommit':        False,
    'raise_on_warnings': True
}

# Configuración de Redis
REDIS_CONFIG = {
    'host':                   config('REDIS_HOST', default='localhost'),
    'port':                   config('REDIS_PORT', default=6379, cast=int),
    'db':                     config('REDIS_DB', default=0, cast=int),
    'password':               config('REDIS_PASSWORD', default=None),
    'decode_responses':       True,
    'socket_connect_timeout': 5,
    'socket_timeout':         5
}

# TTL (tiempo de vida) de la caché de Redis en segundos
REDIS_CACHE_TTL = config('REDIS_CACHE_TTL', default=3600, cast=int)

# Configuración de MQTT
MQTT_CONFIG = {
    'broker_host': config('MQTT_BROKER_HOST', default='localhost'),
    'broker_port': config('MQTT_BROKER_PORT', default=1883, cast=int),
    'username':    config('MQTT_USERNAME', default=None),
    'password':    config('MQTT_PASSWORD', default=None),
    'topic':       config('MQTT_TOPIC', default='telemetry/data'),
    'qos':         config('MQTT_QOS', default=1, cast=int),
    'client_id':   config('MQTT_CLIENT_ID', default='telemetry_endpoint'),
    'keepalive':   config('MQTT_KEEPALIVE', default=60, cast=int)
}

# Configuración de HTTP Server
HTTP_CONFIG = {
    'host':   config('HTTP_HOST', default='0.0.0.0'),
    'port':   config('HTTP_PORT', default=8000, cast=int),
    'reload': config('HTTP_RELOAD', default=False, cast=bool)
}

# Configuración de Rate Limiting
RATE_LIMIT_CONFIG = {
    'requests': config('RATE_LIMIT_REQUESTS', default=100, cast=int),
    'window':   config('RATE_LIMIT_WINDOW', default=60, cast=int)  # segundos
}

# Retraso de solicitud en milisegundos (para evitar sobrecargar el servidor)
REQUEST_DELAY_MS = config('REQUEST_DELAY_MS', default=100, cast=int)

# Configuración de Logging
LOG_CONFIG = {
    'level':        config('LOG_LEVEL', default='INFO'),
    'dir':          BASE_DIR / config('LOG_DIR', default='logs'),
    'max_bytes':    config('LOG_MAX_BYTES', default=10485760, cast=int),  # 10MB
    'backup_count': config('LOG_BACKUP_COUNT', default=5, cast=int),
    'format':       '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'date_format':  '%Y-%m-%d %H:%M:%S'
}

# Verificación de que exista el directorio de registro
LOG_CONFIG['dir'].mkdir(parents=True, exist_ok=True)
(LOG_CONFIG['dir'] / 'devices').mkdir(exist_ok=True)

# Umbrales de validación
VALIDATION_CONFIG = {
    'latitude_min': -90.0,
    'latitude_max': 90.0,
    'longitude_min': -180.0,
    'longitude_max': 180.0
}

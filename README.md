# Telemetry Endpoint - Python

Sistema completo de recepción y procesamiento de datos de telemetría en Python 3.10+, con soporte para HTTP POST y protocolo MQTT, caché Redis, almacenamiento MySQL, validación de datos, cálculo de distancias y logging comprehensivo.

## 📋 Tabla de Contenidos

- [Características](#-características)
- [Requisitos](#-requisitos)
- [Instalación](#-instalación)
- [Configuración](#-configuración)
- [Ejecución](#-ejecución)
- [Uso](#-uso)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [Módulos](#-módulos)
- [Migración a Otras Bases de Datos](#-migración-a-otras-bases-de-datos)
- [Esquemas de Base de Datos](#-esquemas-de-base-de-datos)
- [Solución de Problemas](#-solución-de-problemas)
- [Monitoreo](#-monitoreo)
- [Seguridad](#-seguridad)

## ✨ Características

- ✅ **Recepción de datos**: Soporta HTTP POST y MQTT
- ✅ **Caché Redis**: Almacenamiento en caché de dispositivos para consultas rápidas
- ✅ **Rate Limiting**: Control de límite de peticiones por dispositivo configurable
- ✅ **Validación Robusta**: Validación completa de datos de entrada
- ✅ **Cálculo de Distancia**: Fórmula de Haversine para cálculo preciso de distancias
- ✅ **Logging Completo**: Logs por dispositivo, requests inválidos, sistema y errores
- ✅ **Arquitectura Modular**: Fácil mantenimiento y extensión
- ✅ **Abstracción de base de datos**: Migración simple a otros motores de base de datos
- ✅ **Manejo de Errores**: Registro de errores en base de datos y archivos
- ✅ **Validación de tiempo offline**: Detección de dispositivos fuera de línea

## 🛠️ Requisitos

### Software Requerido
- **Python**: 3.10 o superior
- **MySQL**: 5.7 o superior (o MariaDB 10.2+, PostgreSQL, SQL Server)
- **Redis**: 6.0 o superior
- **MQTT Broker** (opcional): Mosquitto 1.4+ (u otro broker compatible)

## 📦 Instalación

### 1. Clonar o descargar el proyecto

```bash
git clone https://github.com/tenshi98/telemetria-endpoint-Python.git
cd telemetria-endpoint-Python
```

### 2. Crear entorno virtual

```bash
python3 -m venv venv
source venv/bin/activate  # En Linux/Mac
# o
venv\Scripts\activate  # En Windows
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Instalar Base de Datos

```bash
# Conectar a MySQL
mysql -u root -p

# Ejecutar schema
mysql -u root -p < database/schema.sql

# (Opcional) Cargar datos de prueba
mysql -u root -p < database/seed.sql
```

### 5. Instalar Redis (opcional)

```bash
# Ubuntu/Debian
sudo apt install redis-server

# Iniciar Redis
sudo systemctl start redis-server
sudo systemctl enable redis-server
# o
redis-server

# Verificar que Redis esté corriendo
redis-cli ping
# Debe responder: PONG
```

### 6. Instalar Mosquitto (Broker MQTT - opcional)

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y mosquitto mosquitto-clients

# Iniciar Mosquitto
sudo systemctl start mosquitto
sudo systemctl enable mosquitto

# Verificar que está corriendo
sudo systemctl status mosquitto
mosquitto_pub -h localhost -t test -m "hello"

# Probar
mosquitto_sub -t "telemetry/data" -v
```

## ⚙️ Configuración

### 1. Configurar variables de entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar .env con tus configuraciones
nano .env
```

**Configuraciones importantes en `.env`:**

```env
# MySQL
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=telemetria
MYSQL_USER=tu_usuario
MYSQL_PASSWORD=tu_contraseña

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# MQTT (si usas MQTT)
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883
MQTT_TOPIC=telemetry/data

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60
```

## 🏃 Ejecución

### Opción 1: Servidor HTTP (POST)

```bash
# Activar entorno virtual
source venv/bin/activate

# Ejecutar servidor HTTP
python main_http.py
```

El servidor estará disponible en `http://localhost:8000`

### Opción 2: Daemon MQTT

```bash
# Activar entorno virtual
source venv/bin/activate

# Ejecutar daemon MQTT
python main_mqtt.py
```

### Opción 3: Ambos simultáneamente

Abre dos terminales:

**Terminal 1 (HTTP):**
```bash
source venv/bin/activate
python main_http.py
```

**Terminal 2 (MQTT):**
```bash
source venv/bin/activate
python main_mqtt.py
```

## 📡 Uso

### HTTP POST con curl

```bash
# Enviar datos de telemetría completos
curl -X POST http://localhost:8000/telemetry \
  -H "Content-Type: application/json" \
  -d '{
    "Identificador": "DEVICE001",
    "Latitud": -34.603722,
    "Longitud": -58.381592,
    "Sensor_1": 23.5,
    "Sensor_2": 45.2,
    "Sensor_3": 67.8
  }'

# Enviar datos mínimos (solo campos requeridos)
curl -X POST http://localhost:8000/telemetry \
  -H "Content-Type: application/json" \
  -d '{
    "Identificador": "DEVICE002",
    "Latitud": -34.615852,
    "Longitud": -58.368964
  }'
```

### MQTT con mosquitto_pub

```bash
# Publicar datos de telemetría
mosquitto_pub -h localhost -t telemetry/data \
  -m '{
    "Identificador": "DEVICE001",
    "Latitud": -34.603722,
    "Longitud": -58.381592,
    "Sensor_1": 23.5
  }'
```

### Python requests

```python
import requests

data = {
    "Identificador": "DEVICE001",
    "Latitud": -34.603722,
    "Longitud": -58.381592,
    "Sensor_1": 23.5,
    "Sensor_2": 45.2
}

response = requests.post(
    "http://localhost:8000/telemetry",
    json=data
)

print(response.json())
```

### Verificar estado del servidor

```bash
# Health check
curl http://localhost:8000/health

# Información básica
curl http://localhost:8000/
```

## 📂 Estructura del Proyecto

```
telemetria-endpoint-Python/
├── config/
│   ├── __init__.py
│   ├── settings.py              # Configuración centralizada
├── database/
│   ├── schema.sql              # Schema de MySQL
│   └── seed.sql                # Datos de prueba
├── src/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── telemetry.py         # Modelos Pydantic (validación)
│   ├── database/
│   │   ├── __init__.py
│   │   ├── base.py              # Interfaz abstracta de BD
│   │   ├── mysql_adapter.py     # Implementación MySQL
│   │   └── redis_manager.py     # Gestor de Redis
│   ├── services/
│   │   ├── __init__.py
│   │   ├── distance_calculator.py  # Cálculo de distancia Haversine
│   │   ├── rate_limiter.py         # Limitador de peticiones
│   │   └── telemetry_processor.py  # Procesador principal
│   ├── api/
│   │   ├── __init__.py
│   │   ├── http_endpoint.py     # Endpoint HTTP FastAPI
│   │   └── mqtt_subscriber.py   # Suscriptor MQTT
│   └── utils/
│       ├── __init__.py
│       ├── logger.py            # Sistema de logging
│       └── validators.py        # Validadores de datos
├── logs/                        # Directorio de logs
│   ├── app.log                  # Log general
│   ├── invalid_requests.log     # Peticiones inválidas
│   └── devices/                 # Logs por dispositivo
│       ├── DEVICE001.log
│       └── DEVICE002.log
├── main_http.py                 # Punto de entrada HTTP
├── main_mqtt.py                 # Punto de entrada MQTT
├── requirements.txt             # Dependencias Python
├── .env.example                 # Plantilla de configuración
├── .gitignore
└── README.md
```

## 🧩 Módulos

### `config/settings.py`
Gestión centralizada de configuración usando variables de entorno. Permite cambiar fácilmente parámetros sin modificar código.

### `src/models/telemetry.py`
Define modelos Pydantic para validación automática de datos. Asegura que los datos recibidos cumplan con el formato esperado.

### `src/database/base.py`
Interfaz abstracta que define el contrato para adaptadores de base de datos. Permite migrar fácilmente a otros motores de BD.

### `src/database/mysql_adapter.py`
Implementación concreta para MySQL con pool de conexiones, consultas parametrizadas y manejo de transacciones.

### `src/database/redis_manager.py`
Gestiona conexiones a Redis y operaciones de caché. Almacena información de dispositivos para consultas rápidas.

### `src/services/distance_calculator.py`
Implementa la fórmula de Haversine para calcular distancia entre coordenadas GPS en metros.

### `src/services/rate_limiter.py`
Controla el límite de peticiones por dispositivo usando algoritmo de token bucket con Redis.

### `src/services/telemetry_processor.py`
Orquesta todo el pipeline de procesamiento: validación, caché, cálculo de distancia, almacenamiento y logging.

### `src/api/http_endpoint.py`
Endpoint FastAPI que recibe datos via POST. Incluye validación, rate limiting y manejo de errores.

### `src/api/mqtt_subscriber.py`
Suscriptor MQTT que escucha mensajes del broker y los procesa. Incluye reconexión automática.

### `src/utils/logger.py`
Sistema de logging con rotación de archivos. Crea logs separados para aplicación, dispositivos y peticiones inválidas.

### `src/utils/validators.py`
Funciones de validación para coordenadas, identificadores y extracción de IP.

## 🔄 Migración a Otras Bases de Datos

El sistema está diseñado para facilitar la migración a otros motores de base de datos.

### PostgreSQL

**1. Instalar driver:**
```bash
pip install psycopg2-binary
```

**2. Crear adaptador** `src/database/postgresql_adapter.py`:

```python
import psycopg2
from psycopg2 import pool
from src.database.base import DatabaseAdapter

class PostgreSQLAdapter(DatabaseAdapter):
    def __init__(self):
        self.pool = None
    
    def connect(self):
        self.pool = psycopg2.pool.SimpleConnectionPool(
            1, 10,
            host=POSTGRES_CONFIG['host'],
            port=POSTGRES_CONFIG['port'],
            database=POSTGRES_CONFIG['database'],
            user=POSTGRES_CONFIG['user'],
            password=POSTGRES_CONFIG['password']
        )
    
    # Implementar métodos abstractos...
```

**3. Adaptar esquema SQL:**
```sql
-- PostgreSQL usa SERIAL en lugar de AUTO_INCREMENT
CREATE TABLE equipos_telemetria (
    idTelemetria SERIAL PRIMARY KEY,
    Identificador VARCHAR(255) NOT NULL UNIQUE,
    -- ...
);
```

**4. Actualizar endpoints:**
```python
# En http_endpoint.py y mqtt_subscriber.py
from src.database.postgresql_adapter import PostgreSQLAdapter

db_adapter = PostgreSQLAdapter()
```

### SQL Server

**1. Instalar driver:**
```bash
pip install pyodbc
```

**2. Crear adaptador** `src/database/sqlserver_adapter.py`:

```python
import pyodbc
from src.database.base import DatabaseAdapter

class SQLServerAdapter(DatabaseAdapter):
    def connect(self):
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={SQLSERVER_CONFIG['host']};"
            f"DATABASE={SQLSERVER_CONFIG['database']};"
            f"UID={SQLSERVER_CONFIG['user']};"
            f"PWD={SQLSERVER_CONFIG['password']}"
        )
        self.connection = pyodbc.connect(conn_str)
    
    # Implementar métodos abstractos...
```

**3. Adaptar esquema SQL:**
```sql
-- SQL Server usa IDENTITY en lugar de AUTO_INCREMENT
CREATE TABLE equipos_telemetria (
    idTelemetria INT IDENTITY(1,1) PRIMARY KEY,
    Identificador VARCHAR(255) NOT NULL UNIQUE,
    -- ...
);
```

## 📊 Esquemas de Base de Datos

### MySQL

Ver archivo `config/database_schemas.sql` para los esquemas completos.

**Tablas:**
- `equipos_telemetria`: Información de dispositivos
- `equipos_telemetria_datos`: Datos de telemetría
- `equipos_telemetria_errores`: Registro de errores

### Redis

**Estructura de claves:**

```
device:{Identificador}          # Información del dispositivo (JSON)
ratelimit:{Identificador}       # Contador de rate limiting
```

**Ejemplo de datos cacheados:**
```json
{
  "idTelemetria": 1,
  "Identificador": "DEVICE001",
  "Nombre": "Dispositivo de Prueba",
  "UltimaConexion": "2025-12-05T10:00:00",
  "TiempoFueraLinea": "01:00:00",
  "Latitud": -34.603722,
  "Longitud": -58.381592
}
```

## 🐛 Solución de Problemas

### Error de conexión a MySQL

```
Error: Can't connect to MySQL server
```

**Solución:**
- Verificar que MySQL esté ejecutándose: `sudo systemctl status mysql`
- Verificar credenciales en `.env`
- Verificar que el usuario tenga permisos: `GRANT ALL ON telemetria.* TO 'usuario'@'localhost';`

### Error de conexión a Redis

```
Error: Connection refused (Redis)
```

**Solución:**
- Verificar que Redis esté ejecutándose: `sudo systemctl status redis`
- Verificar host y puerto en `.env`
- Iniciar Redis: `sudo systemctl start redis`

### Rate limit excedido

```
HTTP 429: Rate limit exceeded
```

**Solución:**
- Ajustar `RATE_LIMIT_REQUESTS` y `RATE_LIMIT_WINDOW` en `.env`
- Limpiar contador en Redis: `redis-cli DEL ratelimit:DEVICE001`

### Dispositivo no existe

```
Device with Identificador 'DEVICEXXX' does not exist
```

**Solución:**
- Crear dispositivo en la tabla `equipos_telemetria`:
```sql
INSERT INTO equipos_telemetria (Identificador, Nombre, TiempoFueraLinea)
VALUES ('DEVICEXXX', 'Nombre del Dispositivo', '01:00:00');
```

## 📈 Monitoreo

### Ver logs en tiempo real

```bash
# Log general
tail -f logs/app.log

# Log de dispositivo específico
tail -f logs/devices/DEVICE001.log

# Peticiones inválidas
tail -f logs/invalid_requests.log
```

### Consultar datos en MySQL

```sql
-- Últimas 10 mediciones
SELECT * FROM equipos_telemetria_datos 
ORDER BY Fecha DESC LIMIT 10;

-- Errores recientes
SELECT * FROM equipos_telemetria_errores 
ORDER BY Fecha DESC LIMIT 10;

-- Estado de dispositivos
SELECT Identificador, Nombre, UltimaConexion 
FROM equipos_telemetria;
```

### Consultar caché en Redis

```bash
# Ver dispositivo en caché
redis-cli GET "device:DEVICE001"

# Ver todas las claves
redis-cli KEYS "*"

# Ver contador de rate limit
redis-cli GET "ratelimit:DEVICE001"
```

## 🔐 Seguridad

- ✅ Consultas parametrizadas para prevenir SQL injection
- ✅ Validación de datos con Pydantic
- ✅ Rate limiting por dispositivo
- ✅ Logs de peticiones inválidas con IP
- ⚠️ **Recomendación**: Usar HTTPS en producción
- ⚠️ **Recomendación**: Implementar autenticación (API keys, JWT)
- ⚠️ **Recomendación**: Configurar firewall para MySQL y Redis


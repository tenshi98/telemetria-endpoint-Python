"""
Suscriptor MQTT para la recepción de datos de telemetría.

Se suscribe al broker MQTT y procesa los mensajes de telemetría entrantes.
"""

import json
import signal
import sys
import time
from typing import Optional
import paho.mqtt.client as mqtt
from pydantic import ValidationError

from config.settings import MQTT_CONFIG, REQUEST_DELAY_MS, RATE_LIMIT_CONFIG
from src.models.telemetry import TelemetryData
from src.database.mysql_adapter import MySQLAdapter
from src.database.redis_manager import RedisManager
from src.services.telemetry_processor import TelemetryProcessor
from src.services.rate_limiter import RateLimiter
from src.utils.logger import get_app_logger

logger = get_app_logger()


class MQTTSubscriber:
    """
    Suscriptor MQTT para datos de telemetría.

    Se conecta al broker MQTT, se suscribe al topic de telemetría,
    y procesa los mensajes entrantes.
    """

    def __init__(self):
        """Inicializar suscriptor MQTT."""
        self.client: Optional[mqtt.Client] = None
        self.db_adapter: Optional[MySQLAdapter] = None
        self.redis_manager: Optional[RedisManager] = None
        self.telemetry_processor: Optional[TelemetryProcessor] = None
        self.rate_limiter: Optional[RateLimiter] = None
        self.running = False

    def initialize(self):
        """Inicializar conexiones de base de datos y servicios."""
        logger.info("Inicializando suscriptor MQTT...")

        try:
            # Inicializar adaptador de base de datos
            self.db_adapter = MySQLAdapter()
            self.db_adapter.connect()
            logger.info("Conexión MySQL establecida")

            # Inicializar gestor de Redis
            self.redis_manager = RedisManager()
            self.redis_manager.connect()
            logger.info("Conexión Redis establecida")

            # Inicializar procesador de telemetría
            self.telemetry_processor = TelemetryProcessor(
                self.db_adapter,
                self.redis_manager
            )
            logger.info("Procesador de telemetría inicializado")

            # Inicializar limitador de tasa
            self.rate_limiter = RateLimiter(
                self.redis_manager,
                RATE_LIMIT_CONFIG['requests'],
                RATE_LIMIT_CONFIG['window']
            )
            logger.info("Limitador de tasa inicializado")

        except Exception as e:
            logger.error(f"Error al inicializar suscriptor MQTT: {e}")
            raise

    def on_connect(self, client, userdata, flags, rc):
        """
        Callback cuando se conecta al broker MQTT.

        Args:
            client: Instancia del cliente MQTT
            userdata: Datos de usuario
            flags: Banderas de conexión
            rc: Código de retorno (0 = éxito)
        """
        if rc == 0:
            logger.info(f"Conectado al broker MQTT: {MQTT_CONFIG['broker_host']}")

            # Suscribirse al topic de telemetría
            topic = MQTT_CONFIG['topic']
            qos = MQTT_CONFIG['qos']
            client.subscribe(topic, qos)
            logger.info(f"Suscrito al topic: {topic} (QoS {qos})")
        else:
            logger.error(f"Error al conectar al broker MQTT. Código de retorno: {rc}")

    def on_disconnect(self, client, userdata, rc):
        """
        Callback cuando se desconecta del broker MQTT.

        Args:
            client: Instancia del cliente MQTT
            userdata: Datos de usuario
            rc: Código de retorno
        """
        if rc != 0:
            logger.warning(f"Desconexión inesperada del broker MQTT. Código de retorno: {rc}")
            logger.info("Intentando reconectar...")
        else:
            logger.info("Desconectado del broker MQTT")

    def on_message(self, client, userdata, msg):
        """
        Callback cuando se recibe un mensaje del broker MQTT.

        Args:
            client: Instancia del cliente MQTT
            userdata: Datos de usuario
            msg: Mensaje MQTT
        """
        try:
            # Parsear payload JSON
            payload = msg.payload.decode('utf-8')
            logger.debug(f"Received message on topic {msg.topic}: {payload}")

            data_dict = json.loads(payload)

            # Validar datos usando modelo Pydantic
            try:
                telemetry_data = TelemetryData(**data_dict)
            except ValidationError as e:
                logger.warning(f"Error de validación en mensaje MQTT: {e}")
                return

            # Verificar límite de tasa
            if not self.rate_limiter.is_allowed(telemetry_data.Identificador):
                logger.warning(f"Límite de tasa excedido para {telemetry_data.Identificador} (MQTT)")
                return

            # Procesar datos de telemetría
            success, message = self.telemetry_processor.process(
                telemetry_data,
                client_ip="MQTT"
            )

            if success:
                logger.debug(f"MQTT telemetry processed: {telemetry_data.Identificador}")
            else:
                logger.warning(f"Error al procesar telemetría MQTT: {message}")

            # Agregar retraso para evitar sobrecarga del servidor
            if REQUEST_DELAY_MS > 0:
                time.sleep(REQUEST_DELAY_MS / 1000.0)

        except json.JSONDecodeError as e:
            logger.error(f"JSON inválido en mensaje MQTT: {e}")
        except Exception as e:
            logger.error(f"Error al procesar mensaje MQTT: {e}")

    def on_subscribe(self, client, userdata, mid, granted_qos):
        """
        Callback cuando se confirma la suscripción.

        Args:
            client: Instancia del cliente MQTT
            userdata: Datos de usuario
            mid: ID del mensaje
            granted_qos: Niveles de QoS otorgados
        """
        logger.info(f"Suscripción confirmada. ID de mensaje: {mid}, QoS: {granted_qos}")

    def start(self):
        """Iniciar suscriptor MQTT."""
        logger.info("Iniciando suscriptor MQTT...")

        try:
            # Crear cliente MQTT
            self.client = mqtt.Client(
                client_id=MQTT_CONFIG['client_id'],
                clean_session=True
            )

            # Configurar callbacks
            self.client.on_connect = self.on_connect
            self.client.on_disconnect = self.on_disconnect
            self.client.on_message = self.on_message
            self.client.on_subscribe = self.on_subscribe

            # Configurar usuario y contraseña si se proporcionan
            if MQTT_CONFIG['username'] and MQTT_CONFIG['password']:
                self.client.username_pw_set(
                    MQTT_CONFIG['username'],
                    MQTT_CONFIG['password']
                )
                logger.info("Autenticación MQTT configurada")

            # Configurar Last Will and Testament (LWT)
            self.client.will_set(
                "telemetry/status",
                payload="offline",
                qos=1,
                retain=True
            )

            # Conectar al broker
            self.client.connect(
                MQTT_CONFIG['broker_host'],
                MQTT_CONFIG['broker_port'],
                MQTT_CONFIG['keepalive']
            )

            # Publicar estado online
            self.client.publish("telemetry/status", "online", qos=1, retain=True)

            # Iniciar loop
            self.running = True
            logger.info("Suscriptor MQTT iniciado exitosamente")
            self.client.loop_forever()

        except Exception as e:
            logger.error(f"Error al iniciar suscriptor MQTT: {e}")
            raise

    def stop(self):
        """Detener suscriptor MQTT de forma ordenada."""
        logger.info("Deteniendo suscriptor MQTT...")
        self.running = False

        if self.client:
            # Publicar estado offline
            self.client.publish("telemetry/status", "offline", qos=1, retain=True)
            self.client.disconnect()
            self.client.loop_stop()

        if self.db_adapter:
            self.db_adapter.disconnect()

        if self.redis_manager:
            self.redis_manager.disconnect()

        logger.info("Suscriptor MQTT detenido")


# Instancia global del suscriptor para manejo de señales
subscriber: Optional[MQTTSubscriber] = None


def signal_handler(sig, frame):
    """Manejar señales de apagado (SIGINT, SIGTERM)."""
    logger.info(f"Señal {sig} recibida, apagando...")
    if subscriber:
        subscriber.stop()
    sys.exit(0)


def main():
    """Punto de entrada principal para el suscriptor MQTT."""
    global subscriber

    # Registrar manejadores de señales
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        # Crear e inicializar suscriptor
        subscriber = MQTTSubscriber()
        subscriber.initialize()

        # Iniciar suscriptor (bloqueante)
        subscriber.start()

    except KeyboardInterrupt:
        logger.info("Interrupción de teclado recibida")
        if subscriber:
            subscriber.stop()
    except Exception as e:
        logger.error(f"Error fatal en suscriptor MQTT: {e}")
        if subscriber:
            subscriber.stop()
        sys.exit(1)


if __name__ == "__main__":
    main()

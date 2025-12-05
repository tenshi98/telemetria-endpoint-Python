#!/usr/bin/env python3
"""
Punto de entrada del daemon MQTT.

Inicia el daemon suscriptor MQTT para recibir datos de telemetría mediante el protocolo MQTT.
"""

from src.api.mqtt_subscriber import main

if __name__ == "__main__":
    main()

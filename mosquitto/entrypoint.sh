#!/bin/sh
# Start van de broker. Maakt bij de eerste start de dynamic security aan met het beheeraccount van de backend
# (MQTT_ADMIN_USER / MQTT_ADMIN_PASSWORD). Daarna blijft dat bestand staan in het volume, ook bij een nieuwe image.
#
# MOSQUITTO_DATA_DIR kiest waar de gegevens staan (standaard /mosquitto/data). In productie is dat
# /data/mosquitto in het volume app-data, zodat de accounts van de apparaten in de dagelijkse back-up zitten.
set -e

DATA_DIR="${MOSQUITTO_DATA_DIR:-/mosquitto/data}"
mkdir -p "$DATA_DIR"
chown mosquitto:mosquitto "$DATA_DIR"
CONFIG="$DATA_DIR/dynamic-security.json"

if [ ! -f "$CONFIG" ]; then
    if [ -z "$MQTT_ADMIN_PASSWORD" ]; then
        echo "MQTT_ADMIN_PASSWORD ontbreekt: zet het in .env (lokaal) of in de serveromgeving." >&2
        exit 1
    fi
    echo "Dynamic security aanmaken met beheeraccount '${MQTT_ADMIN_USER:-admin}'"
    mosquitto_ctrl dynsec init "$CONFIG" "${MQTT_ADMIN_USER:-admin}" "$MQTT_ADMIN_PASSWORD" >/dev/null
    chown mosquitto:mosquitto "$CONFIG"
fi

# The config names /mosquitto/data/; point it to DATA_DIR
sed "s#/mosquitto/data/#$DATA_DIR/#g" /mosquitto/config/mosquitto.conf > /tmp/mosquitto.conf
exec /usr/sbin/mosquitto -c /tmp/mosquitto.conf

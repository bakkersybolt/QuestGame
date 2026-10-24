# Broker-image voor productie. Lokaal start docker-compose.yml dezelfde image met deze bestanden.
FROM eclipse-mosquitto:2.0.22

COPY mosquitto.conf /mosquitto/config/mosquitto.conf
COPY entrypoint.sh /mosquitto/config/entrypoint.sh

ENTRYPOINT ["/bin/sh", "/mosquitto/config/entrypoint.sh"]

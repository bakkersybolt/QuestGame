# Firmware

C++ voor de DFRobot FireBeetle 2 ESP32-S3 met PlatformIO. Hoe het in elkaar zit staat in `docs/onderdelen/firmware.md`, de berichten in `contract/messages.json`.

```bash
pio run                  # compileren (env dev)
pio test -e native       # tests van lib/ op de laptop
cd .. && appcreator flash   # flashen via USB; appcreator dev laat de USB-poort zolang los
cd .. && appcreator flash --env ota   # bijwerken via wifi (OTA_HOST en OTA_PASSWORD in de root-.env)
```

Daarna eenmalig instellen: `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` vanuit de projectroot. Problemen met flashen of OTA: `docs/beheer.md`.

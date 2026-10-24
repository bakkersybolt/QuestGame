# Firmware

C++ voor de ESP32 met PlatformIO. Hoe het in elkaar zit staat in `docs/onderdelen/firmware.md`, de berichten in `contract/messages.json`.

```bash
pio run                  # compileren (env dev)
pio test -e native       # tests van lib/ op de laptop
cd .. && appcreator flash   # flashen; appcreator dev laat de USB-poort zolang los
```

Daarna eenmalig instellen: `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` vanuit de projectroot.

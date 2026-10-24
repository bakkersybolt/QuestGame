# Tools voor de hardware

Draai ze met de virtualenv van de backend, vanuit de projectroot. Ze gebruiken het contract van de backend (`backend/app/iot/contract.py`).

| Tool | Waarvoor |
| :--- | :--- |
| `backend/.venv/bin/python tools/simulate_device.py` | Een apparaat zonder hardware: stuurt metingen en logs, en beantwoordt commando's. Opties: `--device-id`, `--interval`. |
| `backend/.venv/bin/python tools/provision_device.py --name "Kas links"` | Een ESP32 via USB instellen: wifi, broker en een eigen account. Met `--device-id` stel je een bestaand apparaat opnieuw in. |

Beide hebben de backend nodig (`appcreator dev`). Flashen gaat met `appcreator flash`. Meer staat in `docs/onderdelen/koppeling.md`.

# Contract firmware ↔ backend

`messages.json` beschrijft welke berichten de ESP32's en de backend elkaar sturen: de topics (`devices/<device_id>/<kind>`), de velden per bericht, de commando's met hun argumenten en de foutcodes.

Er zijn twee uitvoeringen, die altijd gelijk moeten blijven:

| Kant | Bestand | Getest door |
| :--- | :--- | :--- |
| Firmware (C++) | `firmware/lib/contract/src/` | `cd firmware && pio test -e native` |
| Backend en tools (Python) | `backend/app/iot/contract.py` | `cd backend && .venv/bin/pytest tests/test_contract.py` |

De frontend haalt de commando's op via `GET /api/v1/contract`, dus die verandert vanzelf mee.

Wijzig het contract met de skill `device-koppeling`. Een wijziging die oude firmware breekt, verhoogt `version`.

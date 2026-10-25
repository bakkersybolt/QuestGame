---
name: hobbyserver-deploy
description: "Zet deze app online op de hobbyserver via GitHub Actions (ghcr.io + Traefik). Gebruik bij 'deploy', 'zet online', 'breng live', 'push naar productie', of als een deploy mislukt is en uitgezocht moet worden waarom."
---

# Deploy naar de hobbyserver

Deze app wordt uitgerold door een push naar `main`: `.github/workflows/deploy.yml` bouwt de
images, zet ze in ghcr.io en start ze op de server. Jij bereidt dat voor, laat de gebruiker
beslissen, en volgt en controleert het daarna. Antwoord in het Nederlands.

**Een push naar `main` = live zetten.** Commit en push dus nooit zonder uitdrukkelijk "ja".

## 0. Mag er al gedeployd worden?

Lees `DEPLOY_ENABLED` in `deploy/app.env`.

- **`false` (ontwikkelfase):** stop hier. Meld dat de app nog niet uitgerold wordt en dat de
  workflow "Build & deploy" in GitHub uitstaat, dus een push naar `main` zet niets live.
  Pushen is dan alleen code delen (wel nog steeds na akkoord). Ga alleen verder als de
  gebruiker uitdrukkelijk zegt dat de app nu live moet.
- **Live zetten (na akkoord):** zet `DEPLOY_ENABLED=true`, voer `gh workflow enable deploy.yml`
  uit en doorloop daarna stap 1 t/m 4 (de secrets uit stap 1.3 ontbreken nog bij de eerste keer).
- **`true`:** ga door met stap 1. Controleer met `gh workflow list --all` dat "Build & deploy"
  op `active` staat; staat hij uit, meld dat dan.

## 1. Controleren vóór de deploy (alleen lezen)

1. **Instellingen**: lees `deploy/app.env`.
   - `APP_NAME`: alleen `a-z`, `0-9` en `-`, begint met letter/cijfer.
   - `APP_DOMAIN` ingevuld, geen `http://`, geen `www.`.
   - `BACKEND_PORT` gelijk aan de poort waarop de backend in de container luistert
     (zoek in `backend/Dockerfile` naar `EXPOSE`/`CMD`/`--port`).
   - Geen geheimen in dit bestand (wachtwoorden, API-sleutels, tokens). Zie je die: stop en meld het;
     ze horen in het GitHub-secret `APP_SECRETS`.
2. **Bestanden aanwezig**: `backend/Dockerfile`, `frontend/Dockerfile`, `deploy/compose.yml`,
   `.github/workflows/deploy.yml`. Ontbreekt er iets: stop en meld het.
3. **Secrets**: `gh secret list` moet `DEPLOY_HOST`, `DEPLOY_SSH_KEY` en `DEPLOY_KNOWN_HOSTS` tonen
   (alleen namen, nooit waarden). Ontbreken ze: de app is nog niet gekoppeld. Leg uit dat de gebruiker
   eenmalig `SERVER_IP=<ip> bash scripts/setup-github-secrets.sh` draait, en stop.
4. **Lokale build als test** (als Docker lokaal draait; anders overslaan en dat melden):
   ```bash
   docker build -q -t deploytest-backend ./backend && docker build -q -t deploytest-frontend ./frontend
   ```
   Mislukt de build: laat de fout zien, leg uit wat er mis is, en stop.
5. **Wat gaat er mee**: `git status --short`, `git log --oneline origin/main..HEAD` en een korte
   samenvatting van de wijzigingen (`git diff --stat`). Wijs op bestanden die er niet in horen
   (`.env`, sleutels, grote bestanden, `node_modules`).
6. **Branch**: staat de gebruiker niet op `main`, vraag dan of de wijzigingen eerst naar `main`
   moeten (merge of PR). Doe dat niet op eigen houtje.

## 2. Toestemming vragen

Vat in een paar regels samen: wat er live gaat, naar welk domein, en eventuele aandachtspunten.
Vraag dan expliciet: **"Zal ik committen en pushen naar `main`? Dat zet het live op https://<APP_DOMAIN>."**
Stel een duidelijke commitboodschap voor. Ga alleen door na een "ja".

## 3. Uitrollen en volgen

```bash
git add <bestanden> && git commit -m "<boodschap>"
git push origin main
sleep 5; gh run list --workflow deploy.yml --limit 1      # run-id opzoeken
gh run watch <run-id> --exit-status
```

## 4. Controleren na de deploy (alleen lezen)

```bash
curl -sS -o /dev/null -w '%{http_code} in %{time_total}s\n' https://<APP_DOMAIN>/
curl -sS -o /dev/null -w '%{http_code} -> %{redirect_url}\n' https://www.<APP_DOMAIN>/
ssh hobbyserver "cd /opt/apps/<APP_NAME> && docker compose ps"
ssh hobbyserver "cd /opt/apps/<APP_NAME> && docker compose logs --tail=30 backend"
```
Goed is: hoofddomein 2xx/3xx, `www` stuurt door (301/308) naar het hoofddomein, alle containers
`Up` (db `healthy`), geen fouten in de backend-log. Meld kort het resultaat met de link.

Broker: `docker compose logs --tail=30 backend | grep -i mqtt` moet "Verbonden met MQTT-broker" tonen, en
`curl -sS -o /dev/null -w '%{http_code}\n' https://<APP_DOMAIN>/mqtt` geeft 400 of 426 (WebSocket verwacht, de route
werkt) en niet 404. Apparaten in productie stel je in met
`backend/.venv/bin/python tools/provision_device.py --api https://<APP_DOMAIN>/api/v1 --broker-uri wss://<APP_DOMAIN>/mqtt --device-id <id>`
en de firmware van `appcreator flash --env prod`.

## 5. Als het misgaat

1. `gh run view <run-id> --log-failed | tail -80` – welke stap faalde?
2. Veelvoorkomende oorzaken:
   | Stap / symptoom | Waarschijnlijke oorzaak |
   |---|---|
   | build faalt | fout in Dockerfile of code; zelfde fout als lokaal |
   | `denied` bij pull | workflow mist `packages: write`, of imagenaam klopt niet |
   | SSH-stap faalt | secrets verkeerd → opnieuw `scripts/setup-github-secrets.sh` draaien |
   | controle-stap: timeout | DNS wijst niet naar de server, of certificaat nog niet klaar (Traefik-log) |
   | 404 | `APP_DOMAIN` klopt niet, of frontend-container draait niet |
   | 502/503 | backend draait niet of luistert op een andere poort dan `BACKEND_PORT` |
   | backend herstart steeds | `docker compose logs backend`: vaak `DATABASE_URL`, migratie of ontbrekend secret |
   | backend: "Broker weigert de verbinding" | `MQTT_ADMIN_PASSWORD` in `.env.generated` past niet bij `/data/mosquitto/dynamic-security.json` (gewijzigd na de eerste start) |
   | apparaat verbindt niet | `/mqtt` geeft 404: Traefik-label van `mosquitto`; TLS-fout op het apparaat: certificaat (Traefik-log) |
3. Serverlogs: `ssh hobbyserver "cd /opt/apps/<APP_NAME> && docker compose logs --tail=80"` en
   `ssh hobbyserver "cd /opt/apps/proxy && docker compose logs --tail=40 traefik"`.
4. Leg uit wat er mis is en stel een oplossing voor **in de code van deze repo**. Repareer nooit
   met de hand op de server. Terugdraaien kan door de vorige commit opnieuw te pushen
   (`git revert`) – ook dat pas na toestemming.

## Regels
- Nooit `.env`-bestanden of secrets tonen; `gh secret list` toont alleen namen, dat mag.
- Nooit `docker compose down -v` of `docker volume rm` op de server (wist de database en `/data`).
- De deploybestanden (`deploy/compose.yml`, `.github/workflows/deploy.yml`, `deploy/SERVER.md`) zijn
  voor alle apps op de server gelijk; pas ze niet zelf aan, meld het als daar iets anders moet.

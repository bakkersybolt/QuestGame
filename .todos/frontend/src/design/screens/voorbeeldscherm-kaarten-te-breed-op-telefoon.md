---
aangemaakt: 2026-10-24
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/design/screens/VoorbeeldScherm.vue
---

# Kaarten Formulier en Lijst in het voorbeeldscherm passend maken op 390 px

## Wat

Op `/_ontwerp/voorbeeld` lopen bij een venster van 390 px breed de kaarten **Formulier** en **Lijst** (het
`grid gap-6 md:grid-cols-2`-blok) rechts buiten het kader: invoervelden, de foutmelding en de lange lijstregel
worden afgekapt. Dit gebeurt in het donkere en het lichte thema.

## Waarom

Gezien bij het controleren van de kleurwijziging voor vuurrood (branch `sprint-1/rode-knoppen`, headless Chrome op
390 px). Het staat los van die wijziging: het blok zelf is niet aangepast. Het voorbeeldscherm is de plek waar een
nieuwe uitstraling eerst op telefoonbreedte wordt bekeken, dus het moet daar zelf goed staan.

## Aanpak

Waarschijnlijk krijgen de grid-kinderen hun minimale breedte van de inhoud (`min-width: auto`). Probeer `min-w-0`
op de twee `section`-kaarten of `grid-cols-1` als basis, en controleer daarna op 390 en 1280 px.

---
aangemaakt: 2026-10-24
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/components/play-area/AddressSearch.vue
  - backend/app/services/geocoding.py
---

# Dubbele en lange adresresultaten inkorten

## Wat

Toon in de adreszoeker van #5 kortere namen en voeg resultaten met dezelfde naam samen (of laat zien waarin ze
verschillen, bijv. de postcode).

## Waarom

Nominatim gaf voor "Domplein Utrecht" vijf resultaten, waarvan twee met exact dezelfde `display_name`, en alle vijf
van meer dan 100 tekens ("Domplein, Domplein, Neude, Janskerkhof, Binnenstad City- En Winkelgebied, …"). Voor een
gebruiker zijn ze niet uit elkaar te houden. Gezien in fase 3 van sprint 1 (screenshot `02-adres-zoeken`).

## Aanpak

Nominatim kan met `addressdetails=1` losse adresdelen geven (straat, huisnummer, plaats, postcode). De backend
kan daarmee een korte naam maken en dubbelen op naam + afgeronde positie weglaten.

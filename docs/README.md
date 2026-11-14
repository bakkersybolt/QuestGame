# Technische documentatie

Voor een ontwikkelaar die QuestGame overneemt: hoe de app nu werkt en hoe je hem beheert. De bedoeling en besluiten staan in `.docs/ontwerp/`, het bouwproces in `.docs/sprints/`, de endpoints op http://localhost:8200/docs.

Bijgehouden met de skill `documentatie`: kort, één onderwerp per bestand, en elk bestand staat in deze index. `backend/tests/test_docs.py` controleert dat automatisch.

| Ik wil weten… | Bestand |
| :--- | :--- |
| Hoe de app in elkaar zit | [architectuur.md](architectuur.md) |
| Hoe ik de app lokaal installeer en start | [lokaal-ontwikkelen.md](lokaal-ontwikkelen.md) |
| Welke poorten de app gebruikt | [lokaal-ontwikkelen.md](lokaal-ontwikkelen.md#poorten) |
| Hoe ik de tests en de documentatiecontroles draai | [testen.md](testen.md) |
| Welke instellingen en omgevingsvariabelen er zijn | [configuratie.md](configuratie.md) |
| Welke beheertaken er zijn | [beheer.md](beheer.md) |
| Hoe inloggen, de rollen (beheerder, speler), het sessiecookie en de WebSocket-controle werken | [onderdelen/inloggen.md](onderdelen/inloggen.md) |
| Hoe het speelveld en de plekken werken (datamodel, regels, geometrie) | [onderdelen/speelveld.md](onderdelen/speelveld.md) |
| Hoe adres zoeken en het voorstel bij OpenStreetMap werken (time-outs, reserveserver, rem) | [onderdelen/openstreetmap.md](onderdelen/openstreetmap.md) |
| Hoe de game-map, het voorstel van doelen en playfield.json werken | [onderdelen/game-map.md](onderdelen/game-map.md) |
| Hoe PDOK werkt: adres zoeken, luchtfoto en bronvermelding | [onderdelen/pdok.md](onderdelen/pdok.md) |
| Hoe het thema, de kleuren en het menu werken | [onderdelen/uitstraling-en-navigatie.md](onderdelen/uitstraling-en-navigatie.md) |
| Hoe de hulpartikelen in de app werken | [onderdelen/hulp.md](onderdelen/hulp.md) |
| Hoe formulieren fouten tonen en opslaan bevestigen | [onderdelen/formulieren.md](onderdelen/formulieren.md) |
| Hoe de ESP32's met de backend praten (broker, contract, accounts) | [onderdelen/koppeling.md](onderdelen/koppeling.md) |
| Hoe de firmware in elkaar zit en hoe ik flash | [onderdelen/firmware.md](onderdelen/firmware.md) |
| Hoe ik zie welke berichten van en naar een controller gaan (Debug-tab) | [onderdelen/debug-logboek.md](onderdelen/debug-logboek.md) |
| Hoe een kind de communicator verbindt en het controlescherm en de spelerkaart werken (koppelen, `mode`, reset) | [onderdelen/onboarding.md](onderdelen/onboarding.md) |
| Hoe de communicator spreekt (vaste zinnen, WAV, LittleFS) | [onderdelen/stem.md](onderdelen/stem.md) |
| Hoe het kompas op de led-ring werkt (stand, doel van de quest, testopdracht) | [onderdelen/kompas.md](onderdelen/kompas.md) |
| Hoe de communicator zijn logboek in stukken stuurt en de backend ze bevestigt | [onderdelen/logboek.md](onderdelen/logboek.md) |
| Hoe de backend rondjes buiten knipt, de buiten-score berekent en een rondje beoordeelt | [onderdelen/rondjes.md](onderdelen/rondjes.md) |
| Hoe ik de game speel zonder communicator (test-modus, paneel rechts) | [onderdelen/test-modus.md](onderdelen/test-modus.md) |
| Hoe #12 Metingen werkt (tijdlijn, spelgebeurtenissen, minuutwaarden) | [onderdelen/metingen.md](onderdelen/metingen.md) |
| Hoe de spelinstellingen en hun versies werken | [onderdelen/spelinstellingen.md](onderdelen/spelinstellingen.md) |

Nieuwe onderdelen (inloggen, een koppeling, een rekenregel) krijgen een eigen bestand in `onderdelen/` volgens het sjabloon van de skill `documentatie`.

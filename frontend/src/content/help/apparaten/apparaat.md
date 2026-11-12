---
title: Een apparaat
category: apparaten
keywords: [apparaat, metingen, logs, commando, verwijderen, wachtwoord, ip-adres, opstartreden, offline, rondjes]
roles: []
status: published
updated: sprint-6-buiten-energie
---

## Wat is het

Dit scherm toont één apparaat in drie tabs. **Overzicht**: wat de controller nu is, de koppeling met de speler, het kompas, zijn onderdelen, de laatste meting, de logs die hij nu stuurt en de commando's die je hem kunt geven. **Live**: metingen van een paar keer per seconde en een ping. **Debug**: alle berichten van en naar de controller, per onderdeel.

## Zo doe je het

1. Onder **Controller** zie je de firmware, het bord, het **IP-adres** en de **Opstartreden**.
2. Onder **Laatste meting** zie je de meest recente waarden. Ze werken zichzelf bij zodra het apparaat iets stuurt.
3. Kies onder **Commando's** een commando, bijvoorbeeld **blink**. Het apparaat bevestigt het; de status wordt dan **Uitgevoerd**.
4. Onder **Live logs** lees je mee wat het apparaat doet, handig als iets niet werkt.

## Goed om te weten

- Een commando komt alleen aan als het apparaat **Online** is.
- **Nieuw wachtwoord** vraagt eerst of je het zeker weet. Kies je **Nieuw wachtwoord maken**, dan werkt het oude meteen niet meer en is het apparaat **Offline** tot je het opnieuw instelt via USB.
- Staat bij **Opstartreden** **Onbekend** nadat het apparaat op de computer was aangesloten, dan is dat normaal.
- **Verwijderen** wist het apparaat met al zijn metingen. Dat kun je niet ongedaan maken.
- Met **Rondjes van dit apparaat** bovenaan zie je de rondjes buiten van deze communicator: zie [Rondjes](../beheer/rondjes.md).
- Zie ook: [Onderdelen van de controller](onderdelen.md), [Live meekijken en bijwerken](live-en-bijwerken.md), [Berichten bekijken (Debug)](debug.md), [Kompas](kompas.md)

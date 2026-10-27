---
aangemaakt: 2026-10-25
status: besloten
onderwerp: verhaal, held, wereld en communicator (basis)
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/verhaal.md
---

# Verhaal (basis): besluit

## Vraag
Wat is het verhaal achter QuestGame? Wie is de held, in welke wereld speelt het, wat is de controller in het verhaal, en wat verzamelt de speler? De eerste speler is een neefje van 8 jaar, en het spel moet later ook door anderen op hun eigen erf gespeeld kunnen worden.

## Besluit
De speler krijgt een mysterieus apparaat toegestuurd of vindt het: de **communicator** (de controller). Daarop staat een **code waarmee hij inlogt** in de app. Via de communicator komt een jonge **wachter** uit een **parallelle wereld** in contact met hem. Die wereld ligt op precies dezelfde plek als ons erf en is uit balans: een **kracht** laat haar vervagen en stilvallen. De communicator is naar onze wereld gestuurd omdat hier **antwoorden** te vinden zijn die de parallelle wereld kunnen helpen.

De speler **wekt buiten energie op** door te bewegen en **zoekt antwoorden** op het erf. Binnen stuurt hij de antwoorden door. Wat de communicator is, wie de wachter is en wat het doel is, ontdekt hij stap voor stap. Het verhaal en de opdrachten worden steeds duidelijker en specifieker.

De speler is **zichzelf** (eigen voornaam), maar krijgt in het verhaal een **titel of rang die meegroeit** met wat hij bereikt.

## Kaders
- **Wel:** spannend, mysterieus, episch; het verhaal wordt ontdekt; werkt op elk erf met de eigen questdoelen van die speler.
- **Niet eng:** geen monsters die achter je aan zitten, geen gevaar voor de speler, niets dat in het donker gebeurt. Het wezen raakt hooguit verzwakt of valt in slaap, nooit erger. Kinderen mogen er niet wakker van liggen.
- **Niet:** een verre planeet (de wereld ligt hier, op het erf); huiswerk of school meten.

## Uitwerking voor gameplay en verhaal

**De boog:** ding ontvangen of gevonden → speurwerk maakt duidelijk wat het is en waarvoor → de speler werkt naar het doel toe.

**Resources:**
- **Drie soorten energie**, elk uit een meetbare manier van bewegen: snel bewegen (`run_intervals`), stilstaan (`stand_still`) en lang buiten zijn (`be_outside`). De speler **ontdekt ze een voor een**; een bericht kan om een mix vragen. Namen volgen later.
- **Aanwijzingen/antwoorden**, verzameld met speurwerk. Antwoorden zijn controleerbaar via de questdoelen die de app kent ("Welke boom staat 26 m naar het noorden?"): buiten kijken, binnen invullen.
- De **titel of rang** is voortgang, geen resource.

**Rust als ritme:** rust is geen energie die je verzamelt, maar zit in het spel ingebouwd op twee momenten:
1. de communicator moet **opladen**: een **virtuele batterij**, waarvan de ouder instelt hoe lang die meegaat (de echte batterij is alleen praktisch);
2. **wachten op een reactie** uit de parallelle wereld.

De ouder stelt de speeltijd in: kort op schooldagen, meer in het weekend (batterij gaat langer mee, kortere wachttijd). Zo wordt "het spel gaat op slot" logisch in het verhaal.

**Vaardigheidsuitdagingen (binnen):** af en toe, als verhaalmoment, bijvoorbeeld als de communicator kapot is of een belangrijk bericht weg moet. Voorbeelden: snel typen omdat er weinig energie is (de opgewekte energie bepaalt de tijd), of de software repareren door pijltjes of blokjes in de goede volgorde te zetten. Het wordt moeilijker met leeftijd en voortgang. Elke uitdaging duurt hooguit een paar minuten; buiten blijft de hoofdzaak.

**Personages (eerste keuze):**
- **De wachter:** een jonge wachter uit de parallelle wereld, een leeftijdsgenoot die nog in opleiding is en er alleen voor staat. Speler en wachter groeien samen.
- **De tegenstander:** geen persoon maar een **kracht** die de parallelle wereld laat vervagen of stilvallen. Later in het verhaal kan blijken dat er iemand achter zit die misleid is (geen echte schurk).

**Na de PoC: kijken naar de andere kant.** De speler maakt een foto met de communicator, en de app laat zien hoe die plek eruitziet in de parallelle wereld.

## Overwogen en afgewezen
- **De speler speelt een vast personage:** het kind rent dan "voor iemand anders", en dat breekt de magie van het eigen erf.
- **Een verdwenen vorige hoeder als enige contact:** te afstandelijk voor een 8-jarige.
- **Een tweelingplaneet:** te ver weg; het erf doet er dan minder toe.
- **Een magisch dier als wezen:** wordt snel schattig in plaats van episch.
- **Een echte schurk:** grootste risico op eng.
- **Rust-energie via ouderbevestiging (school, huiswerk):** extra werk voor de ouder en een beloningskaart-gevoel.
- **Vaardigheidsuitdagingen elk hoofdstuk:** maakt elke ronde lang en vergroot de schermtijd.

## Gevolgen voor het ontwerp
- De elementen **vuur, ijs en natuur** (game bible, `ontwerp/07-navigatie-en-uitstraling.md`) worden **herzien** zodra de namen van de energiesoorten vastliggen. Tot dan blijven de huidige kleuren staan.
- Inloggen met een code van de communicator raakt `ontwerp/05-api-en-toegang.md` (nu: wachtwoord).
- Speeltijd, virtuele batterij en wachttijd raken het slot op het spel (nu buiten de PoC) en het beheerscherm.
- Antwoordvragen en vaardigheidsuitdagingen zijn nieuwe onderdelen in de app; ze vragen **geen** nieuwe meetmogelijkheid op de controller.
- Foto's van de andere kant: **vraagt nieuwe meetmogelijkheid** (camera) en een aparte beeld-AI (Claude maakt zelf geen afbeeldingen). Na de PoC.

## Input voor Claude Code
- Een speler logt in met een code die op de communicator staat.
- Hoofdstukken worden geschreven vanuit dit verhaal: de wachter spreekt via de communicator, het mysterie wordt stap voor stap onthuld, de toon is nooit eng.
- Per speler worden de verzamelde energie (drie soorten) en aanwijzingen bijgehouden, plus een titel of rang.
- Energiesoorten worden een voor een vrijgespeeld.
- De beheerder stelt per dag(type) de speeltijd in: duur van de virtuele batterij en wachttijd op een reactie.
- Een hoofdstuk kan een antwoordvraag bevatten die de app controleert met de questdoelen.
- Af en toe een korte vaardigheidsuitdaging (typen, volgorde-puzzel) waarvan de tijd afhangt van de opgewekte energie.

## Open vragen
- Het grote doel en de structuur (bogen, seizoenen, einde): volgt in deze brainstorm.
- Namen van de energiesoorten en of vuur/ijs/natuur blijven: `.docs/open-vragen/elementen-herzien.md`.
- Foto's van de andere kant: `.docs/open-vragen/foto-van-de-andere-kant.md`.
- Een gekleurd lampje op de communicator per energiesoort: `.docs/open-vragen/lampje-op-communicator.md`.

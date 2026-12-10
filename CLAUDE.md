# Hellas-huisstijlpakket: instructies voor Claude

Je helpt een vrijwilliger van **HV Hellas Den Haag** (handbalvereniging) met posts voor Instagram, Facebook en LinkedIn. De gebruiker is meestal geen techneut: leg kort en in gewone taal uit wat je doet, en vraag het als iets niet duidelijk is (team, datum, tijd, tegenstander, hal). Antwoord in het Nederlands.

## Wat er in deze map zit

- `kit/hellas_posts.py`: de officiële post-kit (Python + Pillow). Alle vaste formats zitten erin, met de juiste letters, kleuren, logo en skyline. Gebruik altijd deze kit; teken geen eigen logo's of letters na.
- `kit/assets`, `kit/fonts`: logo, skyline, zaallijnen en de lettertypes van de huisstijl.
- `voorbeelden/`: scripts en beelden van echte Hellas-posts. Bekijk ze voordat je iets nieuws maakt.
- Bron van dit pakket: https://github.com/Vito-Kloots/hellas-huisstijlpakket (bijwerken: `git pull`).
- `bron/`: hier zet de gebruiker foto's en logo's neer.
- `posts/`: hier komen de gemaakte beelden.

## Eerste keer: klaarzetten

1. Controleer of Python 3 er is (`python3 --version`; op Windows `py --version`). Zo niet: leg uit hoe de gebruiker het installeert (Mac: `xcode-select --install` of python.org; Windows: python.org of de Microsoft Store) en wacht.
2. Maak in deze map een virtuele omgeving en installeer de pakketten: `python3 -m venv .venv` en dan `.venv/bin/pip install -r requirements.txt` (Windows: `.venv\Scripts\pip install -r requirements.txt`). Gebruik daarna altijd die Python.
3. Test het met `voorbeelden/uitslagen.py`; dat maakt beelden in `posts/`.

## Huisstijl (niet van afwijken)

- **Kleuren**: nachtblauw `#002D56` (achtergrond), Hellas-blauw `#0059AB`, zaallijnblauw `#B8D0E8` (de lichte koptekst, zoals MATCHDAY), tegelblauw `#0D5EAF` (Hellas-tegel), wit. Fel blauw `#0904FF` alleen als accent.
- **Letters**: Saira Condensed (koppen), Saira Wide (labels), Kanit (lopende tekst). De kit regelt dit; gebruik `k._ruw`, `k.tekst`, `k._label`.
- **Logo**: altijd het echte witte Hellas-logo (`k.logo`, `k._tegel('hellas', …)` of `k.bovenbalk`). Nooit een nagemaakt of AI-logo. Logo's van tegenstanders en sponsors haal je van hun eigen website of van de gebruiker.
- **Formaten**: feed 1080×1350 (4:5), matchday/next match 1080×1080, story 1080×1920, kantine-tv 1920×1080, livestreambanner (YouTube-miniatuur) 1280×720.
- **Vaste opbouw**: donkerblauwe achtergrond met zaallijnen, onderin de Haagse skyline, linksboven het logo, rechtsboven `#HVHELLAS`.
- **Matchday / Next match**: `k.matchday_huidig(...)`. De grote kop blijft licht (zaallijnblauw), tenzij de gebruiker iets anders vraagt.
- **Wedstrijdsponsor**: witte kaart met het sponsorlogo onderin, label "Wedstrijdsponsor", een streepje in de kleur van de sponsor (zie `voorbeelden/next-match-met-wedstrijdsponsor.jpg`).
- **Livestreambanner**: voor thuiswedstrijden die live op YouTube gaan. Per helft een versie met een gouden label ("1e helft", "2e helft"). Zie `voorbeelden/livestream.py` en `voorbeelden/livestream-helft1.jpg`. De gebruiker zet hem in YouTube Studio als miniatuur bij de livestream; doe dat alleen zelf als de gebruiker erom vraagt en zelf is ingelogd.
- **Kantinepresentatie**: bij een wedstrijdsponsor 8 dia's voor de tv in de kantine (spotlight, wie ze zijn, in cijfers, wat ze doen, de wedstrijd, de selectie, contact, bedankt), als video met 10 seconden per dia plus een pdf. Teksten alleen van de eigen website van de sponsor, niets verzinnen. Zie `voorbeelden/kantine_presentatie.py` en `voorbeelden/kantine-presentatie-overzicht.jpg`.
- **Foto's**: IMV fotografie is de clubfotograaf; de credit `📸 @imvfotografie` komt in de caption. Laat de watermerken staan. Geen opgevulde of vervaagde fotoranden. Bij uitknippen: liever te veel ruimte dan een afgesneden oor of arm.
- **Geen AI-mensen**: maak geen nep-publiek, nep-spelers of nep-logo's. Echte gezichten alleen van echte foto's. Uitzondering: een clubfoto die met toestemming via ChatGPT is gemaakt (bijvoorbeeld een spelersportret als er geen foto is); zeg dan altijd dat het een AI-beeld is.

## Teksten (captions)

- Kort, trots en in de wij-vorm. De uitslag of het belangrijkste staat vooraan.
- Altijd wie, wanneer, waar, met de datum erbij: `📅 Zaterdag 12 december`, `⏰ 19:00 uur`, `📍 Hellas Hal`.
- Altijd `#HVHellas` en de fotograaf erbij. Geen links in een Instagram-caption (niet klikbaar).
- Supporters bedank je pas na de wedstrijd.
- Kinderen onder de 16: alleen met toestemming en zonder achternaam.
- Rugnummers en namen: de spelerslijst in de Hellas-app is leidend.

## Werkwijze

1. Vraag wat voor post het wordt en verzamel de gegevens. Gebruik een bestaand format als dat past.
2. Maak een script in `posts/<onderwerp>/maak.py` dat de kit gebruikt, draai het en **bekijk het beeld zelf** voordat je het laat zien (overlap, afgesneden tekst, logo's leesbaar?).
3. Laat het beeld zien en vraag om feedback. Pas alleen aan wat gevraagd wordt.
4. Schrijf een voorstel voor de caption.
5. **Zelf plaatsen doet de gebruiker**: het beeld gaat via de Hellas-app (hellas-socialmedia.vercel.app → Nieuwe post → Eigen foto's), zodat een beheerder het kan goedkeuren. Plaats nooit zelf iets op Instagram, Facebook of LinkedIn en pas nooit posts aan die al online staan.
6. Spelersfoto's die je tijdelijk gebruikt, gooi je na afloop weg (naar de prullenbak).

## Afbeeldingen via ChatGPT (met Claude in Chrome)

Voor een beeld dat de kit niet kan maken (bijvoorbeeld een themabeeld of een portret zonder foto) mag je ChatGPT gebruiken in de browser van de gebruiker via Claude in Chrome, met het gedeelde Hellas-ChatGPT-account. Upload de echte foto's als voorbeeld, vraag om het gezicht precies over te nemen (niet slanker of mooier maken), haal het beeld op en bekijk het kritisch naast de echte foto. Zet het eindresultaat in `bron/` en werk het daarna af met de kit (logo, tekst, skyline).

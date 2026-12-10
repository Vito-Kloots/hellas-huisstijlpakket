---
name: hellas-post
description: Maak een social-media-post voor HV Hellas in de huisstijl (matchday, next match, uitslagen, programma, support our club, sponsor, opstelling of een eigen ontwerp). Gebruik dit altijd als de gebruiker een post, beeld, flyer of story voor Hellas wil.
---

# Een Hellas-post maken

1. **Vragen**: welk team, welke wedstrijd of welk onderwerp, datum, tijd, hal, tegenstander, wedstrijdsponsor, welke foto. Vul niets zelf in.
2. **Kijken**: open de voorbeelden in `voorbeelden/` die erop lijken en lees de regels in `CLAUDE.md`.
3. **Maken**: script in `posts/<onderwerp>/maak.py` met `kit/hellas_posts.py`. Vaste formats eerst (`matchday_huidig`, `uitslagen`, `programma`, `wedstrijdselectie`, `sponsor_van_de_week`). Voor iets nieuws: bouw het met de bouwstenen van de kit (`bovenbalk`, `zaallijnen`, `skyline`, `_tegel`, `_ruw`, `_label`) zodat het als Hellas blijft voelen.
4. **Controleren**: bekijk het beeld zelf. Valt er tekst weg, overlappen dingen, zijn logo's echt en leesbaar, klopt het formaat (1080×1350 of 1080×1080)?
5. **Laten zien**: toon het beeld, vraag om feedback, pas alleen aan wat gevraagd wordt.
6. **Caption**: schrijf een voorstel in de Hellas-toon (zie `CLAUDE.md`), met datum, tijd, hal en `#HVHellas`.
7. **Afronden**: vertel de gebruiker waar het beeld staat en dat hij het via de Hellas-app indient (Nieuwe post → Eigen foto's).

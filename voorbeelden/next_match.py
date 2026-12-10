"""Voorbeeld: Next match + Matchday HS1 met wedstrijdsponsor (zoals HS1 – HV Aalsmeer HS2, 12 dec 2026).
Zet de foto in bron/ (IMV-foto, liefst zonder tekst erop), het logo van de tegenstander en het sponsorlogo.
Draai:  python voorbeelden/next_match.py"""
import sys, os
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, '..', 'kit')); import hellas_posts as k
B, O = os.path.join(H_, '..', 'bron'), os.path.join(H_, '..', 'posts')

FOTO = f'{B}/foto.jpg'                 # actiefoto van een Hellas-speler
TEGENSTANDER = f'{B}/hva.png'          # logo tegenstander (png met of zonder achtergrond)
SPONSOR = f'{B}/sponsorlogo.png'       # wedstrijdsponsor; laat weg als er geen is
KOPREGEL = 'NEXT HANDBALL LEAGUE 2026/27 / SPEELRONDE 14 / HELLAS HAL/ ZATERDAG 19:00'

for kop, naam in (('NEXT MATCH', 'next-match'), (None, 'matchday')):      # None = MATCHDAY
    img = k.matchday_huidig(FOTO, TEGENSTANDER, thuis=True, kopregel=KOPREGEL, kop=kop,
                            sponsorlogo=SPONSOR if os.path.exists(SPONSOR) else None, sponsorstijl='onder')
    img.convert('RGB').save(f'{O}/{naam}.jpg', quality=93)
print('klaar: posts/next-match.jpg en posts/matchday.jpg')
